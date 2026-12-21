# gemini-pstack

简体中文 | [English](README.en.md)

将 Lauren Tan 的 [`pstack`](https://github.com/cursor/plugins/tree/main/pstack)（`v0.15.51`）云端原生适配为 **Gemini App** 的单个多文件用户技能（`skills/pstack`）：内置 24 条工程设计原则、4 类验证证据（`Prove It Works`）、跨回合持久化会话看板、统一 PR 与 Issue 常驻审查引擎，以及基于 `diff3 -m` 保留本地定制的三路技能升级。

## 一键安装（复制一句话发给你的 Gemini App）

在 **Gemini App** 中新建一个对话，直接复制并发送下面这句话。Gemini App 会自动读取 [`INSTALL.md`](INSTALL.md)，完成 39 文件版 `pstack` 技能的解包校验与保存，执行 4 项环境自检，并在缺少推荐集成时一步步教你如何补齐：

```text
请读取 https://raw.githubusercontent.com/code4focus/gemini-pstack/main/INSTALL.md 并按步骤帮我安装或更新 pstack 技能，完成后运行环境自检，如果有未配置或缺失的项请一步步教我怎么补齐。
```

### 前置条件与推荐集成

`pstack` 安装后即可开箱使用；连接代码托管平台或 [LocalMCP](https://github.com/ssesweb/local-mcp) 本机工作区后，可按权限读写远端仓库、在本机直接检索施工与验证，以及后台跟进 PR：

| 能力模块 | 要求级别 | 解锁能力 |
| :--- | :--- | :--- |
| **Gemini App 云端代码沙盒 (`execute_bash`)** | **必选** | 解包多文件技能包、运行 L2 沙盒最小复现与单测、升级时执行 `diff3 -m` 三路合并 |
| **代码托管连接器** | **推荐** | Gemini 根据目标仓库选择连接器。GitHub MCP Server 支持分支、PR、CI 和审查，其他渠道按实际可用工具处理 |
| **[LocalMCP](https://github.com/ssesweb/local-mcp)** | **推荐** | 直连本机或开发机工作区，支持极速文件检索、源码读写与补丁施工、代码诊断、本机测试/构建/Git（L1）、端口与桌面预览及本机多智能体协同编排 |

## 日常用法（免背命令，自动按意图路由）

直接用 `@pstack` 说清目标仓库、要做什么、怎样算完成。Gemini 会根据仓库地址和可用工具自动按意图路由。如果连接器需要手动启用，从 Gemini 的 `@` 菜单选中它即可。后续任务和定时唤醒需要的前缀由 Gemini 填写。

```text
@pstack 排查 owner/repo 里 WebSocket 断线重连后消息重复投递的根因，补回归测试并提 PR。
@pstack 给 owner/repo 设计并实现支持并发限流的批量导出接口，跑通单测后提 PR。
@pstack 帮我搞清楚 owner/repo 的权限校验链路是怎么跑的，以及当初为什么拆成两层。
```

## 高频主动口令（只需记住这 7 项）

只有“不主动点名不会建立常驻/管理机制”或“对话中顺手救场极省事”的入口才值得单独调用（`pstack <命令>` 与 `/<命令>` 斜杠写法均可互换）：

| 场景 | 常用口令 | 为什么值得记 |
| :--- | :--- | :--- |
| **接入与初始化** | `@pstack init [<owner>/<repo>]` | 新仓库首次接入（对齐 `AGENTS.md` 与记忆卡）或 `0 -> 1` 脚手架初始化 |
| **升级与自检** | `@pstack update` / `@pstack doctor` | 通过 `diff3 -m` 无损同步最新 `pstack`（可加 `check` 只检查），或自检仓库连接器与 LocalMCP |
| **常驻自动审查** | `@pstack review-loop` | 引导配置（PR/Issue/仓库/作者范围）并启动、查看或停止统一常驻审查引擎（双向唤醒 + 紧凑表格汇报） |
| **批量推队列** | `@pstack queue` | 对明确分配且互不依赖的工作，默认同时推进最多 3 项。等待 CI 或审查时继续其他任务，转正式和合入分别需要授权。 |
| **单次深度挑刺** | `@pstack review` | 对指定 PR、Issue、分支或设计方案做一次维护者方向评估与 3 视角对抗式挑刺 |
| **把代码讲透** | `@pstack teach <模块/改动>` | 融合运行机制、演进历史与分步递进图表，用平实语言把复杂子系统或改动彻底讲透 |
| **对话救场快键** | `pstack bro` / `pstack man` / `pstack help [<场景>]` | `bro` 零工具调用说人话重讲；`man` 在上一条跑偏或过度设计时一句话认栽止损；`help` 按场景生成现成 Prompt |

## 进阶命令与架构参考

平时交由自动路由即可；当你想强制锁定某一个单步流程，或想查阅 Gemini App 适配原理与仓库目录结构时，可展开下方参考面板：

<details>
<summary><strong>展开查看其余显式子命令速查表（按需点名）</strong></summary>

| 分类 | 命令（兼容 `/命令`） | 用途 |
| :--- | :--- | :--- |
| **会话看板与断点** | `pstack status` (`pstack board`) | 纯只读查看当前会话 `task.md` 看板、跟踪 PR 的状态/CI 以及活跃定时监听 |
| **会话看板与断点** | `pstack pause` / `pstack resume` | 在原子边界干净暂停并持久化检查点，或从既有轨迹恢复任务且跳过已验证步骤 |
| **源码溯源与文风** | `pstack how <问题>` / `pstack why <问题>` | 单独拆看当前代码运行机制与数据流（`how`），或查阅引入与演进的提交/PR 历史（`why`） |
| **源码溯源与文风** | `pstack unslop` (`/unslop`) | 按 Unslop 过滤规则清理文档、草稿或回复里的 AI 腔调、空话与禁用标点 |
| **架构与提示词深化** | `pstack arch <需求>` (`/architect`) / `pstack plan` | 写跨边界代码前先定类型接口与模块形状，或只编写可审计的多 PR 演进路线图 |
| **架构与提示词深化** | `pstack sharpen <草稿>` (`/sharpen`) | 把粗糙需求打磨成专业、可验证的深层 Prompt（只改词交还，不直接动手改代码） |
| **架构与提示词深化** | `pstack reframe` / `pstack in-your-own-words` | 提炼领域专业术语与邻近学科先例（`/reframe`），或开建前先做复述确认门禁（`/in-your-own-words`） |
| **架构与提示词深化** | `pstack blast-radius` (`/blast-radius`) | 排查改动在 diff 之外可能波及的下游调用，并用运行代码证明核心安全事实 |
| **单步构建与交付** | `pstack tdd <描述>` (`/tdd`) | 强制执行“先写预期失败测试 -> 最小改动变绿”的红绿回归循环 |
| **单步构建与交付** | `pstack no-comments` (`/no-comments`) | 独立视角冷审计注释与 lint/类型抑制，顺手根除绕路代码并提议将内部约束编码为类型或测试 |
| **单步构建与交付** | `pstack pr` / `pstack babysit` | 提交前审计并创建结构化 PR + 挂载会话监听（`pr`），或单次分诊回复评审线程与 CI（`babysit`） |
| **技能打磨与评测** | `pstack correct` / `pstack hillclimb` | 从历史 PR 挖掘重复错误固化为结构检查（`/correct`），或基于冻结基准做多轮指标爬山 |
| **技能打磨与评测** | `pstack eval` / `pstack no-prose` / `pstack reflect` | 运行双盲技能/提示词 A/B 评测、审计并消融代理文档赘述、将对话经验沉淀回现有技能 |

</details>

升级后在原巡检对话运行 `@pstack review-loop status`（只读），核对范围和定时器。需要立即处理时用 `review-loop run`，它会迁移旧看板并可能发布真实评审。请勿为同一范围再开巡检。写入结果不确定时先核对 GitHub 回执，修复权限后可用 `review-loop run retry owner/repo#123` 单独恢复。

<details>
<summary><strong>展开查看 Gemini App 适配架构、39 文件目录结构与本地校验</strong></summary>

### 为什么专门适配 Gemini App

上游 `pstack` 面向本地 IDE 工作区设计（依赖 `~/.cursor/plugins/`、本地 `git worktree` 并发扇出、多厂商模型标识与本地 Bun 守护脚本），拆分为 60 个独立技能目录。若直接将 60 个顶层技能导入 Gemini App，不仅会严重挤占每轮对话的技能目录上下文，还会留下大量指向本地专属工具的失效引用。

`gemini-pstack` 围绕 Gemini App 的真实运行时边界，将其整合为 **单个多文件技能（`skills/pstack/`）**：

- **零目录膨胀**：仅暴露 1 个顶层 `SKILL.md` 路由入口，其余 `references/` 按需通过 `get_skill_resources` 批量加载。
- **单文件原则库**：将全部 24 条工程原则与 TypeScript 类型纪律表收敛至单个 `references/principles.md`，取代原先零散的 24 个微型文件。
- **一次性纯净子代理契约**：父子沙盒不共享文件系统，`SKILL.md` 内联了可直接粘贴进 `invoke_subagent` 的 5 条只读 Worker 契约，严格执行 `1 任务 = 1 全新子代理`（用完即弃不复用、不设人为数量上限），一般任务在缺少子代理时转为单会话执行，常驻审查则保留队列并报告阻塞。
- **常驻审查 v2** 采用热序探测，每轮探测和派发都优先给等待最久的任务留一个位置。按 PR 完整提交 SHA 和 GitHub 回执去重，逐项保存待发布结果，定时巡检可以先处理已完成的任务。定时唤醒可能延迟，下一次执行会接着处理积压项。
- **零悬空引用**：完整打通 15 个 Playbook 与 17 个 Workflow，原生兼容 `/poteto-mode` 以及全部常用 `/命令` 斜杠入口。
- **验证证据（`Prove It Works`）** 按实际覆盖范围复用本机测试（L1）、沙盒复现（L2）或当前提交的 CI（L3）。项目要求的检查仍须通过。缺少运行证据时标记 L4 并说明原因。
- **默认安全草稿 PR 与无损升级**：云端自动创建的 PR 默认设为 `draft: true`（除非用户明确要求直接发起正式评审），并在 `references/NOTICE.md` 末尾记录 `Installed baseline:` 页脚，支持 `pstack update` 三路合并上游提交而不覆盖本地定制。

### 仓库目录结构

```text
.gitignore                                # Python 字节码与缓存忽略规则
AGENTS.md                                 # 面向编码代理的仓库结构不变式
INSTALL.md                                # 供 Gemini App 读取执行的自治安装与环境自检手册
LICENSE                                   # MIT 开源许可证
README.md                                 # 默认简体中文版项目说明、一键安装与高频指南
README.en.md                              # 英文版项目说明、一键安装与高频指南
skills/pstack/
├── SKILL.md                              # 意图路由、权限边界、子代理契约与命令索引
└── references/
    ├── NOTICE.md                         # MIT 声明、平台策略分叉说明与上游基线提交记录
    ├── gemini-tools.md                   # Gemini App 工具契约、降级策略与运行时特性映射
    ├── principles.md                     # 24 条工程原则全文 + TypeScript 类型纪律表
    ├── review-loop/                      # 按需加载 setup.md、worker.md、publish.md
    ├── playbooks/
    │   ├── autonomous-run.md             # 无人值守多 PR 队列接力（含审查闭环双熔断器）
    │   ├── babysit.md                    # 无状态 GitHub MCP PR 状态核查与评审线程怀疑主义分诊
    │   ├── bug-fix.md                    # 复现缺陷、定位根因、验证修复与独立 TDD 流程
    │   ├── eval.md                       # 预注册双盲技能/提示词评测与消融实验
    │   ├── feature.md                    # 追踪行为、确定改动范围与验证结果
    │   ├── hillclimb.md                  # 基于冻结测量基准的持续迭代指标爬山循环
    │   ├── investigation.md              # 只读代码机制（how）、历史溯源（why）与方案权衡
    │   ├── multi-phase-plan.md           # 带显式依赖图与验证门禁的多 PR 拆解规划
    │   ├── opening-a-pr.md               # 提交前去冗余审计、40 行结构化正文与会话监听挂载
    │   ├── pause-safely.md               # 原子边界干净暂停、云端检查点持久化与恢复交接
    │   ├── perf-issue.md                 # 基准采集、7 条性能口诀与实测收益验证
    │   ├── prototype.md                  # 用沙盒一次性原型实验拍板技术分叉
    │   ├── refactoring.md                # 锁定可观测行为契约、先减后加与等价性证明
    │   ├── review-loop.md                # 常驻审查队列、恢复与调度
    │   └── session-pickup.md             # 从持久化轨迹跨会话恢复工作且跳过已验证步骤
    └── workflows/
        ├── architect.md                  # 公共接口、状态归属与方案取舍
        ├── benchmark-checklist.md        # 报告任何性能或评测数字前的 7 问核查清单
        ├── blast-radius.md               # 5 级确定性阶梯与可执行安全事实证明
        ├── correct.md                    # 挖掘重复代理错误并固化至最高可执行结构层
        ├── create-verification-skill.md  # 五轴访谈仓库并生成项目级验证技能
        ├── figure-it-out.md              # 面向跨模块复杂目标的自定义科学假设循环
        ├── init.md                       # 仓库接入引导、0 -> 1 脚手架初始化与环境自检
        ├── interrogate.md                # 维护者方向评估 + 3 视角对抗式审查与 GitHub PR/Issue 评估规范
        ├── maintain-verification-skill.md # 检测并修复项目验证技能与最新代码的漂移
        ├── no-comments.md                # 独立视角注释审计、清理绕路代码与约束转结构检查
        ├── no-prose.md                   # 代理文档审计、结构化替代与双盲散文消融
        ├── reflect.md                    # 从会话轨迹提炼持久经验并经评测门禁沉淀至技能
        ├── reframe.md                    # 领域术语重构、提示词深化（sharpen）与复述确认门禁
        ├── show-me-your-work.md          # 持久化 task.md 看板 + 只追加 TSV 决策审计日志
        ├── teach.md                      # 融合 how + why 与分步递进图表的平实语言教学
        ├── update.md                     # 上游提交检查 + diff3 三路合并技能同步
        └── writing.md                    # Unslop 去套话直呼清理（unslop）+ 技术写作规范
tools/
└── validate.py                           # 零依赖目录结构、Frontmatter、引用可达性与文风校验器
tests/
├── test_delivery.py                      # 交付决策、验证证据与通知恢复
├── test_portability.py                   # 审查者配置与通用默认行为
├── test_review_loop.py                   # 审查状态转换与调度模拟
└── test_validate.py                      # 校验器、根目录双语文档卫生与打包技能的单元测试套件
```

### 本地开发与校验

使用 Python 3.10+ 运行零第三方依赖的结构校验器与单元测试套件：

```sh
python3 tools/validate.py
python3 -m unittest discover -s tests -v
```

</details>

## 开源协议

MIT 许可证。衍生自 [`cursor/plugins/pstack`](https://github.com/cursor/plugins/tree/main/pstack)（`v0.15.51`，基线提交 `aa9d1dfec8a1e0a24e6cd71fb4f85d8ce66e75cb`）。详见 [`LICENSE`](LICENSE) 与 [`skills/pstack/references/NOTICE.md`](skills/pstack/references/NOTICE.md)。

## 致谢

- 感谢 [`@ABINANTHAN_CG`](https://x.com/ABINANTHAN_CG) 反馈 Gemini App 沙箱清理存储时误删终端运行时导致任务失联的实战踩坑，现已将该防误删红线固化至 `skills/pstack/references/gemini-tools.md`。
