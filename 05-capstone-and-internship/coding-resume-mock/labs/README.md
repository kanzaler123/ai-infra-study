# Lab · AI/Agent Infra 高频面试手撕四件套 (`coding-resume-mock`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，零外部依赖）
- **Red→Green 练法**：
  1. 先运行 `python scripts/run-labs.py --node coding-resume-mock` 确认红灯（`TODO`）；
  2. 打开 `exercise.py`，限时 25 分钟闭卷补全四大面试高频原语：
     - **Online Softmax (1D / 2D)**（FlashAttention 核心数值稳定递推）；
     - **LRU Prefix Block Cache**（`OrderedDict` $O(1)$ 最长前缀块命中与淘汰）；
     - **Token-Bucket Rate Limiter**（单调时钟限流与突发容量封顶）；
     - **Async Bounded Retry Runner**（`Semaphore` 置于重试循环内、超时控制、指数退避与严禁吞掉 `CancelledError`）；
  3. 反复运行 `python scripts/run-labs.py --node coding-resume-mock` 直到全部测试转绿；
  4. 运行故障注入演练 `python scripts/run-labs.py --node coding-resume-mock --mode bugs`，观察 `exp(1000)` 溢出、锁内退避堵死健康请求与墙钟回拨三大高频挂科点；
  5. 参考实现位于 `solution.py`。
