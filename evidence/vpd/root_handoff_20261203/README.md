# 唯一 Root 写入权交接｜2026-12-03

这是同一 VPD 原生任务的一次授权交接，不是第二套任务系统。实际是否生效先核对远端分支及当前原生锁；CANDIDATE_FREEZE、原生事务结果中的 NOT_PUBLISHED 是各自生成时的状态，不能当最终发布结论。

- 原根真实线程：`01a0ffab-c9b7-7c40-b55b-e51535c156dd`。
- 继任根真实线程：`01a23a0f-c76f-7450-846f-fa08be9fab38`，原生应用确认工作区为 `C:/Users/Administrator/OneDrive/文档/ChatGPT/蒸馏审美`。
- 唯一权威字段：原任务锁 `codex_takeover.root_authority`，同时镜像到原检查点和 adapter；角色仍为 ROOT_EXECUTOR_ONLY。原生任务、阶段、唯一下一动作、作品、计数、预算、摄影保护、真人验收权不变。
- 历史合同 V2、历史 Figma/审稿事件中的旧 Root ID 和 cwd 保持原字节，不做全局替字。

## 原生入口

先按 START_HERE 读取最新分支原生状态。用自己真实聊天执行以下只读身份检查，不得设置或伪造 CODEX_THREAD_ID：

```powershell
python -B scripts/vpd_codex_takeover.py --check-writer --actor ROOT_EXECUTOR
```

它只检查本地已提交的唯一写入者身份；正式业务写入还要通过现有远端 HEAD、分支、并发、预算、原生完整校验和事务回滚。未提交的交接记录不能授权继任者，旧根在交接后也不能靠删除记录恢复权限。生效后的新根真实入口结果必须由目标聊天自己核对，旧根或单元模拟不能代替。

原生完整校验保持不变：

```powershell
python -B scripts/verify_visual_memory.py --vpd-state --status-card
```

宿主依赖已升级时，先由宿主 load_workspace_dependencies 查询真实 Python 路径。使用目标聊天已恢复的隔离运行时，保留原 Python/Pillow/Node/sharp/librsvg 版本和原 helper SHA 探针：

```powershell
& '<实际核对的宿主Python.exe>' -B scripts/vpd_frozen_runtime_entry.py --runtime-root '<已恢复的vpd-frozen-runtime绝对路径>'
```

仅需调用原写入入口时，明确使用 `--mode writer --` 后接原参数。它不是其他脚本执行器，不修改身份、全局缓存、像素门槛或历史 cwd。新聊天的逻辑工作区不改变旧 Figma 事件的实际创建目录；正式历史验证仍在原活动副本或同父目录的已授权副本进行。不要把历史 cwd 重写成新聊天目录。

## 证据与失败边界

- AUTHORIZATION_AND_IDENTITIES.json：通过原生 read_thread 取得的必要授权句、两个真实聊天及工作区，原根另核对实际环境身份。未复制完整私人聊天。
- 两条历史顶层引用：START_HERE 原 971e7487… 与写入脚本原 e9b9cac6… 改指本目录同 SHA 的冻结快照；旧回执保持原字节。最新 START_HERE 5550f130… 和当前代码另行绑定。
- TEST_EXECUTION.json：11项策略测试及旧根两种真实只读身份检查；策略参数模拟不冒充新根真实执行。
- INDEPENDENT_REVIEW_1_RAW.md：首次 FAIL 保留。INDEPENDENT_REVIEW_2_RAW.md：修复后仅允许进入一次原生事务验证的 PASS，不代表可发布或交接已完成。实际模型 gpt-6-astra/high 由原生 turn_context 核对；子代理有共享文件系统，不宣称操作系统只读沙箱。
- NATIVE_TRANSACTION_RESULT.json / NATIVE_TRANSACTION.log：原程序的真实退出码、事务后锁与检查点、失败时四份原生文件是否精确回滚。必须看实际结果。
- INDEPENDENT_REVIEW_3_RAW.md：完整原生事务实际exit0之后，最终独立核对允许正常提交推送；仍要求发布后远端回读和新旧根真实身份检查，不代替真人审美验收。
- 后续业务由继任聊天推进；本次不结算 S7 新反馈、不制作图片、不改 Figma、不运行付费 API 审核。项目额外付费额度仍为零。
