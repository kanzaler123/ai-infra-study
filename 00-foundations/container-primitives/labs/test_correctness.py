import importlib
import os
import unittest

mod = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
CgroupV2Quota = mod.CgroupV2Quota
CgroupEnforcer = mod.CgroupEnforcer
PidNamespace = mod.PidNamespace
validate_mount_path = mod.validate_mount_path


class TestContainerPrimitives(unittest.TestCase):
    def test_cgroup_memory_oom_137_and_swap_disable(self):
        # Hardened config: memory.max=128MB, memory.swap.max=0
        cg = CgroupEnforcer(CgroupV2Quota(memory_max_bytes=128, memory_swap_max_bytes=0))
        r1 = cg.allocate_memory(100)
        self.assertTrue(r1["ok"])
        self.assertEqual(r1["exit_code"], 0)

        r2 = cg.allocate_memory(40)  # 140 > 128 -> immediate OOM kill 137
        self.assertFalse(r2["ok"])
        self.assertEqual(r2["exit_code"], 137)
        self.assertEqual(r2["signal"], "SIGKILL")
        self.assertEqual(cg.oom_kills, 1)

        # Unhardened config with swap allowed spills to swap instead of clean OOM
        cg_swap = CgroupEnforcer(CgroupV2Quota(memory_max_bytes=128, memory_swap_max_bytes=128))
        rs = cg_swap.allocate_memory(200)
        self.assertTrue(rs["ok"])
        self.assertTrue(rs["swapped"])
        self.assertEqual(cg_swap.swap_current, 72)

    def test_cgroup_pids_max_blocks_fork_bomb_with_eagain(self):
        cg = CgroupEnforcer(CgroupV2Quota(memory_max_bytes=1024, pids_max=4))
        # Starts with pids_current=1 (init), so 3 forks succeed and the 4th hits EAGAIN
        for _ in range(3):
            self.assertTrue(cg.fork_process()["ok"])
        res = cg.fork_process()
        self.assertFalse(res["ok"])
        self.assertEqual(res["errno"], 11)
        self.assertEqual(res["error"], "EAGAIN")
        self.assertEqual(cg.pids_rejected, 1)

    def test_cgroup_cpu_cfs_throttling_and_wall_timeout_124(self):
        # 0.5 core quota: 50ms per 100ms period; wall timeout = 200ms
        cg = CgroupEnforcer(
            CgroupV2Quota(
                memory_max_bytes=1024,
                cpu_max_us=50_000,
                cpu_period_us=100_000,
                wall_timeout_ms=200,
            )
        )
        # 100ms CPU burst under 0.5 core takes 100ms CPU + 50ms throttle wait = 150ms wall
        r1 = cg.consume_cpu(100_000)
        self.assertTrue(r1["ok"])
        self.assertEqual(r1["nr_throttled"], 1)
        self.assertEqual(r1["throttled_us"], 50_000)
        self.assertAlmostEqual(r1["elapsed_wall_ms"], 150.0, places=2)
        self.assertAlmostEqual(r1["cpu_quota_cores"], 0.5, places=3)

        # Another 60ms CPU burst pushes elapsed wall past 200ms -> exit_code 124!
        r2 = cg.consume_cpu(60_000)
        self.assertFalse(r2["ok"])
        self.assertEqual(r2["exit_code"], 124)

    def test_pid_namespace_remapping_and_pid1_signal_immunity(self):
        ns = PidNamespace()
        init_pid = ns.spawn(14520, "python-app")
        worker_pid = ns.spawn(14521, "worker")
        self.assertEqual(init_pid, 1)
        self.assertEqual(worker_pid, 2)
        self.assertEqual(ns.to_container_pid(14520), 1)
        self.assertEqual(ns.to_host_pid(2), 14521)
        self.assertIsNone(ns.to_container_pid(99999))  # host process invisible!

        # PID 1 without custom handler ignores SIGTERM!
        sig1 = ns.send_signal(1, "SIGTERM", has_custom_handler=False)
        self.assertFalse(sig1["terminated"])
        self.assertEqual(sig1["reason"], "pid1_ignores_default_signal")
        self.assertIn(1, ns.visible_pids())

        # Normal PID 2 exits with 143 on SIGTERM; PID 1 dies with 137 on SIGKILL
        sig2 = ns.send_signal(2, "SIGTERM")
        self.assertTrue(sig2["terminated"])
        self.assertEqual(sig2["exit_code"], 143)
        sig1_kill = ns.send_signal(1, "SIGKILL")
        self.assertTrue(sig1_kill["terminated"])
        self.assertEqual(sig1_kill["exit_code"], 137)
        self.assertEqual(ns.visible_pids(), [])

    def test_mount_path_jail_blocks_traversal_and_readonly_writes(self):
        # Allowed write inside /workspace tmpfs
        ok_w = validate_mount_path("/srv/sbx/c1", "/workspace/script.py", write=True)
        self.assertTrue(ok_w["allowed"])
        self.assertEqual(ok_w["resolved_path"], "/workspace/script.py")

        # Traversal from /workspace into /etc blocked by read-only rootfs (EROFS = 30)
        ro_escape = validate_mount_path("/srv/sbx/c1", "/workspace/../etc/passwd", write=True)
        self.assertFalse(ro_escape["allowed"])
        self.assertEqual(ro_escape["errno"], 30)
        self.assertEqual(ro_escape["resolved_path"], "/etc/passwd")

        # Host jail escape via relative ../ or prefixed host path blocked (EACCES = 13)
        host_escape1 = validate_mount_path("/srv/sbx/c1", "../../etc/shadow", write=False)
        host_escape2 = validate_mount_path("/srv/sbx/c1", "/srv/sbx/c1/../../etc/shadow", write=False)
        self.assertFalse(host_escape1["allowed"])
        self.assertEqual(host_escape1["errno"], 13)
        self.assertFalse(host_escape2["allowed"])
        self.assertEqual(host_escape2["errno"], 13)

        # Reading system file inside read-only rootfs is permitted
        ok_r = validate_mount_path("/srv/sbx/c1", "/etc/hostname", write=False)
        self.assertTrue(ok_r["allowed"])


if __name__ == "__main__":
    unittest.main()
