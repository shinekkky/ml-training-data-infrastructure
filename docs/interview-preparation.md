# ML Training Data Infrastructure v0.1.0 面试准备

本文只基于当前仓库代码与配置回答，不补充代码中不存在的功能、性能数字或设计。项目是 v0.1.0 的 Python 工程基础，不是完整的数据平台。

| 事实 | 当前值 |
| --- | --- |
| 包名 / 版本 | `mlinfra` / `0.1.0` |
| Python | `>=3.11,<3.13`，3.11 为 baseline |
| 运行时依赖 | 仅 `PyYAML>=6.0.2,<7` |
| CLI | `argparse`，`env` 与 `config validate` |
| 构建后端 | Hatchling，`src` layout，console script `mlinfra` |
| 测试 | 49 个（unit + integration smoke） |
| 本地 statement coverage | 99%（212 statements / 3 missed） |
| CI | Ubuntu + Windows × Python 3.11 + 3.12，上传 coverage.xml |
| Docker | `Dockerfile` 存在，但 build/run **未验证**（Docker engine 不可用） |

回答时建议明确区分“代码已经做到的”和“路线图里的”。尤其是 Docker：不能因为仓库里有 Dockerfile、README 里有命令，就说镜像构建或运行成功；当前没有验证证据，CI 中也没有 Docker job。

## G1 项目定位

### Q1. 为什么要做这个项目？它的定位是什么？

**面试官考察点**：动机是否真实，是否能说清“基础层”和“业务层”的边界。

**结合项目代码的回答**：`README.md` 把 `mlinfra` 定义为 “A Python-based engineering foundation for machine learning training data infrastructure”，并明确 v0.1.0 只是 engineering foundation。`pyproject.toml` 的 description 是 “Engineering foundation for machine learning training data infrastructure”。v0.1.0 实际只提供四类能力：YAML 配置读取与校验（`src/mlinfra/config.py`）、日志初始化（`src/mlinfra/logging.py`）、路径解析（`src/mlinfra/utils/paths.py`）、环境诊断（`src/mlinfra/environment.py`），再由 `src/mlinfra/cli.py` 暴露成 CLI。做它的原因是后续数据管理、加载、训练模块都需要稳定的配置入口、日志约定、跨 checkout/wheel 的路径规则和可复现的环境排障手段；先把这些地基做成可安装、可测试、可 CI 的包，再讨论数据功能。

**可能的追问**：为什么不用现成框架？——代码层面能确认的是项目没有引入任何数据/训练框架依赖，运行时只有 PyYAML；没有仓库证据表明做过框架选型对比，回答时应避免编造对比结论，可以谈“先建立最小可验证基础”的工程取舍。

**当前项目尚未覆盖的部分**：没有任何 dataset、storage、DataLoader、profiling、PyTorch 训练或分布式执行代码；`docs/architecture.md` 的 “System boundaries” 明确把它们列为未来工作。

### Q2. 项目现在有多完整？哪些明确不做？

**面试官考察点**：是否会夸大完成度，是否理解“可发布的基础包”和“数据平台”的差别。

**结合项目代码的回答**：当前完成的是 v0.1.0 工程基础：可安装包、CLI、配置校验、日志、路径工具、环境诊断，以及 49 个测试和 GitHub Actions 配置。`README.md` 明确写着它不管理数据集、不读取图像、不加载 batch、不训练模型、不运行分布式任务。`docs/architecture.md` 的 “System boundaries” 也逐项列出当前不实现的能力，并强调没有 placeholder business modules 或相关依赖。因此正确的表述是“v0.1.0 是工程基础版本”，不是“训练数据基础设施已经完成”。

| 已经有 | 明确没有 |
| --- | --- |
| `mlinfra env` 环境诊断 | 数据集元数据管理 |
| `mlinfra config validate` YAML 校验 | 存储适配器 |
| 标准库 console/file logging | DataLoader / 高性能加载 |
| checkout / editable / wheel 路径解析 | profiling |
| 49 个测试 + CI matrix | PyTorch 训练、分布式执行 |

**可能的追问**：99% coverage 是否说明功能完整？——不能。覆盖率只说明当前代码行被执行过，不能替代功能范围；详见 Q23。

**当前项目尚未覆盖的部分**：没有 schema 校验、没有配置合并/覆盖机制、没有日志轮转、没有真实 GPU 或 Docker 验证；这些都不是 v0.1.0 的交付内容。

### Q3. 后续 roadmap 是什么？如何避免范围蔓延？

**面试官考察点**：是否能把“未来计划”与“当前实现”分开，是否有交付边界意识。

**结合项目代码的回答**：`docs/architecture.md` 的 “System boundaries” 列出 dataset registry/manifest/versioning、storage adapters、PyTorch DataLoader、training loop、profiling 与 distributed execution 等未实现能力。`docs/release-acceptance-checklist.md` 的 review gates 要求在开始后续功能前 review foundation，并明确“Do not start it without explicit approval”。这说明 roadmap 只是方向，不是已实现模块；仓库里没有为这些能力预埋业务代码或依赖。

**可能的追问**：为什么不在 v0.1.0 先搭一个 DataLoader 骨架？——骨架会引入未经验证的接口和依赖，违背“no placeholder business modules”的当前边界；应先稳定配置、路径、日志和测试基础设施。

**当前项目尚未覆盖的部分**：没有后续版本的具体接口设计、验收标准或排期；本文也不能替项目编造这些内容。

## G2 Python 工程化

### Q4. 为什么采用 `src` layout？

**面试官考察点**：是否理解 import 路径、可安装包和测试隔离。

**结合项目代码的回答**：源码位于 `src/mlinfra/`，`pyproject.toml` 的 `[tool.hatch.build.targets.wheel]` 指定 `packages = ["src/mlinfra"]`。这种布局让仓库根目录本身不是包的父目录，避免在 checkout 根目录直接 `python` 时意外 import 到源码而掩盖“包是否真的安装成功”的问题；测试和 CLI 都应针对已安装的 `mlinfra` 运行。另一个直接证据是 `src/mlinfra/__init__.py` 用 `importlib.metadata.version("mlinfra")` 获取 `__version__`，未安装时这个调用没有可用的 distribution metadata，会失败，因此项目本来就把“先安装”作为前提。

**可能的追问**：`src` layout 的代价是什么？——开发时必须 `pip install -e ".[dev]"`，不能只 `python src/...`；但换来更接近真实安装环境的 import 行为。

**当前项目尚未覆盖的部分**：没有多包 monorepo 或 namespace package 场景；也没有在 CI 中单独验证“从仓库根目录误 import 源码”的防护测试。

### Q5. 为什么用 Hatchling，而不是直接放几个脚本？

**面试官考察点**：是否理解 Python 打包、entry point、依赖元数据，而不是只会写脚本。

**结合项目代码的回答**：`pyproject.toml` 使用 PEP 517 build backend `hatchling.build`，声明 `requires-python`、运行时依赖、dev extras 和 console script：`mlinfra = "mlinfra.cli:main"`。安装后由 pip 生成 `mlinfra` 可执行入口，测试 `tests/integration/test_smoke.py` 正是通过 `shutil.which("mlinfra", path=sysconfig.get_path("scripts"))` 找到它。若只是普通脚本，就需要手动设置 `PYTHONPATH`、自己处理参数入口和版本信息，也无法让 `importlib.metadata.version("mlinfra")` 工作。Hatchling 还支持本项目需要的 editable 安装方式：`[tool.hatch.build]` 设置 `dev-mode-exact = true`，注释说明这是用 import hook 代替在 `.pth` 中写死源码路径，避免 Python 3.11/3.12 在 Windows 非 UTF-8 locale 下解码 `.pth` 时出问题；`docs/architecture.md` 进一步说明动机是非 ASCII checkout 路径。

**可能的追问**：`dev-mode-exact` 解决的是什么具体问题？——当 checkout 路径包含中文等非 ASCII 字符时，传统 editable `.pth` 可能按 Windows locale 解码而失败；import hook 绕开了这条路径。为什么不用 setuptools？——仓库只体现了 Hatchling 的选择，没有对比记录，回答时应把“项目事实”和“通用工程理由”分开。

**当前项目尚未覆盖的部分**：没有 sdist 发布验证、没有签名/私有索引发布流程；CI 也没有构建 wheel 的独立 job（见 Q7）。

### Q6. editable install 和 wheel install 有什么区别？

**面试官考察点**：是否理解开发安装和发行安装的行为差异，以及何时需要重新安装。

**结合项目代码的回答**：`pip install -e ".[dev]"` 是 editable install，源码改动会直接影响已安装包；项目通过 Hatchling 的 import hook 实现，而不是把源码路径硬编码进 `.pth`。`pip install .` 会构建并安装 wheel，包文件被复制到 site-packages，源码后续改动不会自动反映，需要重新安装。`docs/development-guide.md` 明确提醒：改依赖或 entry point 后要重装。`tests/integration/test_smoke.py` 在临时目录中调用已安装的 `mlinfra` 和 `python -m mlinfra.cli`，验证的是安装后的入口，而不是在仓库里直接跑模块。

**可能的追问**：为什么改了代码但 CLI 没变？——如果是 wheel 安装，需要重装；如果是 editable，检查是否装了另一个环境/另一个 `mlinfra`。为什么 entry point 改动必须重装？——console script 是安装时生成的包装器，不会随源码热更新。

**当前项目尚未覆盖的部分**：没有自动化测试同时覆盖 editable 和 wheel 两种安装模式；CI 目前只用 editable（`ci.yml` 中 `pip install -e ".[dev]"`）。

### Q7. 为什么要在 checkout 之外验证 wheel？

**面试官考察点**：是否知道“本地能跑”不等于“发布物能跑”，是否理解路径回退会掩盖打包问题。

**结合项目代码的回答**：`src/mlinfra/utils/paths.py` 的 `get_project_root()` 在找不到 checkout 时会回退到当前工作目录，`load_default_config()` 又会在 checkout 中优先读 `configs/default.yaml`。如果只在仓库里测试，源码路径、repo 配置和 cwd 可能共同掩盖“wheel 里缺少 `default.yaml`”或“entry point 没生成”的问题。正确做法是在仓库外的新目录、干净环境中安装 wheel，再运行 `mlinfra --version`、`mlinfra config validate` 和 `python -m mlinfra.cli config validate`，确认不依赖 checkout。当前 `tests/integration/test_smoke.py` 已经把 cwd 设为 `tmp_path`，但 CI 安装的是 editable 包，所以它验证的是安装入口和 cwd 回退，不是严格意义上的 wheel 内容；真正的 wheel-outside-checkout 检查仍是发布验收步骤。Dockerfile 里虽然有 `pip install .`，但 Docker 未验证，不能拿来当作已知通过的证据。

**可能的追问**：editable 下这个 smoke test 还有价值吗？——有，它验证 console script、子进程、cwd 回退和默认配置路径；但它不能证明 wheel 的 package data 完整。wheel 安装后 `__file__` 在 site-packages，`get_project_root()` 才会走 cwd fallback，进而依赖包内 `default.yaml`。

**当前项目尚未覆盖的部分**：CI 没有 `python -m build` + 在临时 venv 安装 wheel 的 job；没有在 checkout 外自动比对 wheel 内资源清单。

### Q8. 为什么默认 YAML 要打进包里？

**面试官考察点**：是否理解 package data 与运行场景，而不是默认“仓库里有文件就等于安装后有”。

**结合项目代码的回答**：仓库有两份内容相同的默认配置：`configs/default.yaml` 和 `src/mlinfra/default.yaml`，当前都是 `logging.level: INFO`。`src/mlinfra/config.py` 的 `load_default_config()` 先尝试 `get_project_root() / configs/default.yaml`，存在就读取；否则用 `importlib.resources.files("mlinfra").joinpath("default.yaml")`，并通过 `as_file()` 取得可读路径。wheel 安装到 site-packages 后没有仓库的 `configs/` 目录，如果包内不带默认配置，`mlinfra config validate`（不带 `--config`）在 checkout 外就会失败。`tests/unit/test_config.py::test_default_falls_back_to_package_resource` 把 `get_project_root` 指到临时目录，验证包内资源可用，并与 checkout 的 `configs/default.yaml` 解析结果比较，防止两份配置漂移。

**可能的追问**：两份文件如何保持一致？——目前靠测试比较解析后的默认值；这是有意的重复，代价是修改时要同步两处。`as_file()` 的作用？——把 package resource 转成文件系统路径，兼容资源不一定以普通文件存在的打包形式。

**当前项目尚未覆盖的部分**：没有自动生成或同步两份 YAML 的脚本；没有在构建产物层面检查 `default.yaml` 是否被 wheel 收录的自动化断言。

## G3 配置与安全

### Q9. 为什么用 `yaml.safe_load`？

**面试官考察点**：是否理解 YAML 反序列化的安全边界，以及配置应当只是数据。

**结合项目代码的回答**：`src/mlinfra/config.py` 使用 `yaml.safe_load(config_path.read_text(encoding="utf-8"))`，没有使用 `yaml.load` 或 `FullLoader`。配置文件应当只包含字典、列表、标量等数据，不应该构造任意 Python 对象；`tests/unit/test_config.py::test_invalid_or_unsafe_yaml` 专门用 `!!python/name:builtins.print` 验证这类标签会被拒绝并转成 `ConfigError`。注意 `safe_load` 只是避免任意对象构造，并不等于完整的配置安全方案：代码没有 schema、类型约束、大小限制或 sandbox。

**可能的追问**：`safe_load` 就绝对安全吗？——不应过度承诺；它降低了反序列化执行风险，但不替代输入校验、资源限制和信任边界设计。为什么不用 JSON？——当前默认配置和 README 的约定是 YAML，且 PyYAML 是唯一运行时依赖。

**当前项目尚未覆盖的部分**：没有 schema 校验、未知 key 检查、配置合并/环境变量覆盖、YAML 资源消耗限制；`config validate` 只检查“非空 mapping”。

### Q10. 如何区分文件不存在、YAML 非法、根类型非法？

**面试官考察点**：异常分类是否清晰，是否会把所有失败都混成一个错误。

**结合项目代码的回答**：`load_config()` 先用 `resolve_project_path()` 得到路径，然后 `read_text()`。文件不存在时 `FileNotFoundError` 从 `read_text()` 直接向外传播（属于 `OSError`），不会被包装；只有 `yaml.YAMLError` 和 `ValueError` 会被捕获并转成 `ConfigError("Invalid YAML in ...")`。解析成功后再判断 `isinstance(config, dict) and config`，不满足则抛 `ConfigError("Expected a non-empty YAML mapping in ...")`。因此三类失败在调用方是可见区分的：

| 输入情况 | 实际异常 | CLI 表现 |
| --- | --- | --- |
| 文件不存在 | `FileNotFoundError`（`OSError`） | `Could not read configuration: ...`，退出码 1 |
| YAML 语法/构造错误 | `ConfigError`，`__cause__` 是 `yaml.YAMLError` | `Invalid YAML in ...`，退出码 1 |
| 根不是非空 mapping | `ConfigError` | `Expected a non-empty YAML mapping ...`，退出码 1 |
| 合法非空 mapping | 返回 `dict` | `Valid configuration: ...`，退出码 0 |

**可能的追问**：空文件算什么？——`safe_load` 返回 `None`，走“非空 mapping”错误；`{}`、`null`、纯列表、纯标量、只有注释也都是同一类。为什么 `FileNotFoundError` 不包成 `ConfigError`？——保留文件系统语义，调用方可以区分“路径问题”和“内容问题”，CLI 也能给出不同前缀。

**当前项目尚未覆盖的部分**：没有重复 key 检测、编码错误专门分类（`UnicodeDecodeError` 属于 `ValueError`，会被归入 `ConfigError`）、文件权限错误的专门测试。

### Q11. `ConfigError` 和 CLI 退出码是怎么设计的？

**面试官考察点**：异常层次、错误信息、CLI 契约是否一致。

**结合项目代码的回答**：`ConfigError` 继承 `ValueError`（`src/mlinfra/config.py`），因此调用方既可以精确捕获 `ConfigError`，也可以按 `ValueError` 统一处理配置内容问题。`src/mlinfra/cli.py::_validate_config()` 捕获 `(OSError, ValueError)`：如果是 `ConfigError`，直接打印其消息；否则加上 `Could not read configuration: ` 前缀。成功时打印 `Valid configuration: <path>` 或 `default configuration`，返回 0；配置失败返回 1。`argparse` 的参数语法错误由标准库以退出码 2 报告。`docs/architecture.md` 的退出码表和 `tests/unit/test_cli.py` 的断言与之一致：`--help`/`--version` 为 0，配置错误为 1，缺少子命令为 2。

**可能的追问**：为什么不让 `ConfigError` 继承 `Exception`？——继承 `ValueError` 更符合“内容值不合法”的语义，也方便 CLI 用 `(OSError, ValueError)` 一次覆盖文件错误和内容错误。错误信息为什么要带路径？——排障时需要知道是哪一个文件失败。

**当前项目尚未覆盖的部分**：没有结构化错误码（只有 0/1/2）、没有 JSON 错误输出、没有为每种 `ConfigError` 定义子类型；也没有测试 `resolve_project_path` 抛出的 Windows partial-anchor `ValueError` 在 CLI 中的完整文案。

### Q12. `load_default_config()` 的回退顺序是什么？

**面试官考察点**：是否理解 checkout、editable、wheel 三种运行形态，以及“显式输入不回退”的原则。

**结合项目代码的回答**：`load_default_config()` 的逻辑是：先取 `get_project_root()`，如果 `<root>/configs/default.yaml` 是文件，就用 `load_config()` 读它；否则用 `importlib.resources` 读取包内 `mlinfra/default.yaml`。在 checkout 中，`get_project_root()` 会找到仓库根，因此优先使用仓库配置；在 wheel 安装且 cwd 不是 checkout 时，根回退到 cwd，仓库配置不存在，于是使用包内默认。`docs/architecture.md` 还强调：显式 `--config` 指向的文件缺失时，**不会**回退到默认配置；`load_config()` 会让 `FileNotFoundError` 传播，CLI 返回 1。这个区分很重要：默认值是“用户没指定”的兜底，不是“指定了但读不到”的静默替代。

**可能的追问**：editable 安装在仓库外运行时会用哪份？——`get_project_root()` 的 editable 分支会根据模块源码路径找回 checkout，因此通常仍读 checkout 的 `configs/default.yaml`；这也说明为什么 wheel 场景必须另外验证包内默认配置。

**当前项目尚未覆盖的部分**：没有环境变量或用户级配置文件覆盖；没有配置优先级链（CLI > env > 默认）；没有多份默认配置的合并。

## G4 日志

### Q13. 为什么重复调用 `setup_logging()` 会重复输出日志？

**面试官考察点**：是否理解 logging handler 的累积机制和 root logger 的传播。

**结合项目代码的回答**：Python 的 `logging.getLogger()` 返回同一个 root logger，`addHandler()` 不会自动去重；每次 `setup_logging()` 若都无条件 `addHandler(StreamHandler())`，旧的 handler 仍在列表里，于是一条日志会被多个 handler 各输出一次，文件句柄也可能泄漏。`tests/unit/test_logging.py::test_reinitialization_does_not_duplicate_handlers` 直接验证了这一点：连续两次 `setup_logging(log_file=...)` 后，发一条 `unique message`，stderr 和文件里都只出现一次；并且第一次创建的 FileHandler 在重配后 `stream is None`，说明它被关闭了。

**可能的追问**：为什么不用 `logging.basicConfig()`？——`basicConfig()` 默认只在 root 没有 handler 时生效，重复调用通常不会按新参数重建；本项目需要可控地替换自己的 handler，所以自己实现。重复 handler 的实际危害？——重复日志、文件重复写入、句柄泄漏、测试间互相污染。

**当前项目尚未覆盖的部分**：没有日志轮转、保留策略、并发写入保护；没有针对异常退出时 handler 清理的专门测试。

### Q14. `_mlinfra_handler` 如何实现 handler 所有权和去重？

**面试官考察点**：是否能在不破坏第三方 handler 的前提下做局部重配置。

**结合项目代码的回答**：`src/mlinfra/logging.py` 定义 `_OWNER_ATTRIBUTE = "_mlinfra_handler"`。`setup_logging()` 先创建新的 console/file handler，给每个新 handler `setattr(handler, _OWNER_ATTRIBUTE, True)` 并设置 formatter 和 level；然后遍历 `logger.handlers[:]` 的副本，只移除并 `close()` 带有该属性的旧 handler，最后把新 handler 加回去。这样 pytest、第三方库或宿主应用注册的 handler 不会被误删。测试断言原有 handler 仍在，重配后数量是 `existing + 2`（console + file），再改为无文件时是 `existing + 1`。

**可能的追问**：为什么用属性而不是全局 registry？——实现简单，handler 对象自身携带所有权标记，不需要额外的生命周期管理；缺点是依赖约定，外部代码若复制该属性会被误认为 mlinfra 的 handler。为什么先创建新 handler 再删旧的？——当前实现如此；这也意味着新 FileHandler 创建失败时旧 handler 尚未被移除。

**当前项目尚未覆盖的部分**：没有多线程同时调用 `setup_logging()` 的同步保护；没有 handler 工厂/配置对象；没有把所有权机制扩展到子 logger。

### Q15. console handler 和 file handler 有什么区别？

**面试官考察点**：是否理解标准库 handler 的输出目标、编码和目录准备。

**结合项目代码的回答**：`setup_logging()` 总是创建一个 `logging.StreamHandler()`，默认写到 stderr；只有传入 `log_file` 时才追加 `logging.FileHandler(path, encoding="utf-8")`。文件路径先经过 `resolve_project_path()`，父目录用 `ensure_directory()` 创建，因此相对路径会锚定项目根，嵌套目录也能自动建立。两个 handler 使用同一个 formatter：`%(asctime)s %(levelname)s %(name)s: %(message)s`，并设置相同的数值 level；root logger 的 level 也会被设置。测试 `test_console_and_file_logging` 验证 console 内容与文件内容一致、时间戳开头是数字、异常包含 traceback，并且低于阈值的日志不出现。

**可能的追问**：为什么 console 是 stderr 而不是 stdout？——`StreamHandler()` 默认如此，便于把诊断日志与普通输出分离；当前项目没有改这个默认。文件为什么指定 UTF-8？——避免 Windows 默认编码导致中文/特殊字符写入失败。日志级别字符串如何解析？——`logging.getLevelNamesMapping()`，无效值抛 `ValueError`。

**当前项目尚未覆盖的部分**：没有 log rotation、压缩、保留天数；没有 JSON/structured logging；没有按模块配置不同 level；没有日志采样或脱敏。

### Q16. 多进程训练场景下的日志还需要什么？

**面试官考察点**：是否能识别当前实现的边界，而不是把单进程方案直接套到分布式训练。

**结合项目代码的回答**：当前 `setup_logging()` 只配置当前进程的 root logger，没有 `QueueHandler`/`QueueListener`、没有按 rank 分文件、没有进程标识字段、没有跨进程锁或集中收集。多进程同时写同一个文件会出现行交错、轮转竞争和缓冲问题；如果要支持，需要明确每个 rank 写独立文件还是汇总到一个 listener 进程，formatter 中加 rank/worker id，并处理启动/关闭顺序。这些都属于未来工作，当前代码没有实现，也没有训练进程可验证。

**可能的追问**：为什么不能直接让每个进程都调 `setup_logging(log_file=同一路径)`？——多个 `FileHandler` 独立打开同一文件，写入不是原子协调的，容易交错；轮转时还会互相抢文件。当前项目没有解决这个问题，不能声称支持多进程训练日志。

**当前项目尚未覆盖的部分**：没有分布式/多进程测试，没有日志收集端，没有 rank 感知；甚至没有训练入口。

## G5 路径与环境

### Q17. Windows 和 Linux 的路径差异是什么？项目怎么处理？

**面试官考察点**：是否真的处理过跨平台路径，而不是只会在 Linux 上写 `os.path.join`。

**结合项目代码的回答**：`src/mlinfra/utils/paths.py` 基于 `pathlib.Path`，但额外处理了 Windows 的 anchor 语义：`resolve_project_path()` 先 `expanduser()`，绝对路径直接 `resolve()`；若 `candidate.anchor` 非空但不是绝对路径，就抛 `ValueError`。这覆盖了 `C:local.yaml`（盘符相对路径，依赖该盘当前目录）和 `\local.yaml`（当前盘根路径）这类“看起来像绝对路径、实际不是”的输入。`tests/unit/test_paths.py` 用 `Path("C:local.yaml").anchor == ""` 作为 skip 条件，在 POSIX 上跳过这两个 Windows 专用用例。相对路径统一锚定 `get_project_root()`，并且 `resolve()` 会规范化 `..`；测试验证 `configs/../inputs/samples.yaml` 解析到 checkout 下的 `inputs/samples.yaml`。

**可能的追问**：为什么 `C:local.yaml` 危险？——它没有指定完整绝对路径，却依赖进程/盘的当前目录，行为随环境变化；拒绝它比猜测更安全。路径是否做了 sandbox？——没有；`docs/architecture.md` 明确说允许显式绝对路径和父级遍历，`resolve_project_path` 不做越界限制。

**当前项目尚未覆盖的部分**：没有 UNC 路径、网络盘、符号链接、大小写不敏感文件系统的专门测试；没有路径 sandbox；POSIX 上不会执行 Windows anchor 用例。

### Q18. 为什么不能只用 cwd 当作项目根？`get_project_root()` 怎么找根？

**面试官考察点**：是否理解 cwd 是“调用上下文”，不是“代码位置”；是否能把 checkout、editable、wheel 三种情况讲清楚。

**结合项目代码的回答**：cwd 取决于用户从哪里执行命令：可能在仓库子目录、任意临时目录，wheel 安装后甚至完全不在 checkout 中。如果直接把 cwd 当根，`mlinfra config validate --config configs/default.yaml` 在 `src/` 下执行就会锚错位置；反过来，wheel 场景又不能用源码路径硬找仓库。`get_project_root()` 因此分三级：第一，从 `Path.cwd().resolve()` 开始，依次检查自身和所有 parents，只有同时存在 `pyproject.toml` 与 `src/mlinfra/__init__.py` 才算 checkout，最近的一个获胜；第二，如果 cwd 找不到，就看当前模块 `__file__` 的 parents，找满足同样标记且模块确实位于该候选的 `src/` 下的 checkout，这对应 editable 安装；第三，都找不到就回退 cwd，这对应 wheel 安装。测试分别覆盖“嵌套目录仍找到外层 checkout”“只有 pyproject 不够”“editable 源码找回 checkout”“site-packages 模块回退 cwd”。

**可能的追问**：为什么要求两个 marker，而不是只看 `pyproject.toml`？——`tests/unit/test_paths.py::test_root_is_nearest_checkout` 在嵌套目录里单独放了 `pyproject.toml`，结果仍返回外层 checkout，说明单 marker 会把子项目/工具目录误判为根。为什么 nearest 优先？——支持在更大的仓库中定位最近的 `mlinfra` checkout，而不是一路找到最外层。

**当前项目尚未覆盖的部分**：没有处理多个 `mlinfra` checkout 嵌套的歧义提示；没有对符号链接 checkout 的专门测试；wheel fallback 到 cwd 时，如果 cwd 恰好是另一个 checkout，会优先认那个 checkout，这是当前规则的副作用。

### Q19. 为什么可选 GPU 探测失败不能让诊断失败？

**面试官考察点**：是否理解“诊断工具”与“准入门禁”的区别，是否能避免误报。

**结合项目代码的回答**：`src/mlinfra/environment.py::main()` 的 docstring 明确写 “optional probe failures do not fail the report”，函数最后固定 `return 0`。Git 和 NVIDIA 都只是可选探测：机器没装 Git、容器里没有 `nvidia-smi`、驱动异常，都不应该让整个 `mlinfra env` 变成失败；报告应把事实标签打出来，让人判断。`tests/unit/test_environment.py::test_main_succeeds_when_optional_probes_fail` 模拟 Git 缺失和 GPU 探测失败，仍断言返回 0，并检查 `Git: command missing` 与 `NVIDIA GPU: failed (exit code 1)` 的输出。尤其重要的是：`nvidia-smi` 不存在时 `_probe_nvidia()` 返回 `command missing`，detail 追加 “GPU presence unknown”，而不是 “no devices”——缺少工具只能说明未知，不能推断没有 GPU。

**可能的追问**：那 `env` 命令永远不会失败吗？——当前实现总是返回 0；它定位为 informational report，不是 readiness gate。为什么不用非零退出码提示缺 GPU？——会把“可选工具缺失”和“诊断本身失败”混在一起；调用方难以区分。

**当前项目尚未覆盖的部分**：没有可选的严格模式（例如 CI 要求必须有 GPU 时返回非零）；没有机器可读的 JSON 诊断输出；没有区分“驱动异常导致 failed”与“硬件确实不可用”的进一步分类。

### Q20. GPU 探测有哪几种状态？5 秒超时和缺失 `nvidia-smi` 分别意味着什么？

**面试官考察点**：异常路径是否覆盖完整，状态语义是否精确。

**结合项目代码的回答**：`environment.py` 用 `_Status(StrEnum)` 定义五种状态，`_run_command()` 负责把 subprocess 结果映射过去；`_COMMAND_TIMEOUT_SECONDS = 5`，调用 `subprocess.run(..., shell=False, stdout=PIPE, stderr=STDOUT, encoding="utf-8", errors="replace", timeout=5, check=False)`。

| status | 触发条件 | 语义 |
| --- | --- | --- |
| `available` | 返回码 0 且 stdout 非空 | 命令可用 |
| `command missing` | `FileNotFoundError` | 工具不存在；GPU 是否存在未知 |
| `no devices` | 输出行（去空白、casefold、去尾部句点）等于 `no devices were found` / `no devices found` | 工具在，但报告没有设备 |
| `failed` | 其他 `OSError`、非零返回码、stdout 为空 | 探测失败，detail 带原因 |
| `timeout` | `subprocess.TimeoutExpired` | 5 秒内未完成 |

`_probe_nvidia()` 还会在 `available` 或 `failed` 且输出匹配 “no devices” 时改判 `no devices`，因此 `nvidia-smi` 以退出码 6 输出 “No devices found.” 时不会被误报成普通失败。测试覆盖了 8 种 outcome，包括权限错误、NVML 版本不匹配、空输出和带 bytes 输出的超时。

**可能的追问**：为什么超时是 5 秒？——代码常量如此，用于避免诊断被挂起的驱动拖死；这是一项工程取舍，不是性能基准。为什么 stderr 合并到 stdout？——便于把驱动错误原样展示。缺 `nvidia-smi` 是否等于没 GPU？——不等于，代码明确写 “GPU presence unknown”。

**当前项目尚未覆盖的部分**：没有真实 GPU/驱动环境测试（测试全部模拟 subprocess）；没有超时后的进程树清理策略；没有可配置超时；没有解析 GPU 型号/显存等详细信息。

### Q21. 跨平台可用内存是怎么检测的？

**面试官考察点**：是否理解 ctypes、平台分支、单位换算和失败降级。

**结合项目代码的回答**：`environment.py` 不依赖 psutil。Windows 分支定义 `_MemoryStatusEx` 结构体，字段顺序是 32-bit `DWORD` 后接 64-bit `DWORDLONG`，设置 `dwLength = ctypes.sizeof(memory)`（测试断言为 64），通过 `ctypes.WinDLL("kernel32").GlobalMemoryStatusEx` 查询，成功时返回 `ullAvailPhys` 字节数；`AttributeError`/`OSError` 时返回 `None`。Linux 分支读取 `/proc/meminfo`，只认 `MemAvailable:`，要求值恰好两个字段且第二个是 `kB`，非负后乘以 1024；文件缺失、格式异常、单位不对都返回 `None`。其他平台返回 `None`，最终打印 `Available memory: unknown`，不会让诊断失败。平台分支还用 `platform.version()` 展示 Windows 版本，因为 Windows 11 可能仍报告 release “10”。

**可能的追问**：为什么 Windows 不用 `os.sysconf`？——Windows 没有这个概念，需要 Win32 API；`GlobalMemoryStatusEx` 能给出可用物理内存。容器里看到的是容器配额还是宿主机？——`docs/architecture.md` 明确提醒可能反映 host 而非容器 quota，当前实现没有 cgroup 感知。为什么用 `MemAvailable` 而不是 `MemFree`？——`MemAvailable` 更接近可分配内存；代码只解析这一项。

**当前项目尚未覆盖的部分**：没有 cgroup v1/v2 配额读取；没有 macOS 分支；没有对异常结构体/ABI 的真实 Windows 测试（测试用 monkeypatch 模拟 `WinDLL`）；没有内存单位之外的总量/使用率报告。

## G6 测试与 CI

### Q22. 49 个测试是怎么组织的？

**面试官考察点**：测试分层、隔离手段、是否依赖真实环境。

**结合项目代码的回答**：`pyproject.toml` 设置 `testpaths = ["tests"]`，并启用 `--strict-config --strict-markers`。测试分两层：

| 位置 | 关注点 | 收集数 |
| --- | --- | --- |
| `tests/unit/test_cli.py` | 参数解析、退出码、命令分发 | 6 |
| `tests/unit/test_config.py` | 合法/缺失/非法 YAML、根类型、默认配置回退 | 11 |
| `tests/unit/test_logging.py` | console/file、重复初始化、非法级别 | 3 |
| `tests/unit/test_paths.py` | checkout 识别、editable/wheel 回退、目录创建、Windows anchor | 8（POSIX 跳过 2 个） |
| `tests/unit/test_environment.py` | NVIDIA 状态、Linux/Windows 内存、报告输出 | 20 |
| `tests/integration/test_smoke.py` | 已安装 CLI 的 subprocess 冒烟 | 1 |

`tests/conftest.py` 的 `checkout` fixture 在 `tmp_path` 里创建最小假的 checkout（`pyproject.toml` + `src/mlinfra/__init__.py`），让单元测试不依赖真实仓库。`test_logging.py` 还有 autouse fixture 保存/恢复 root logger 的 level 和 handlers，避免测试互相污染。单元测试通过 monkeypatch 模拟 `subprocess.run`、`ctypes.WinDLL` 和平台信息，不访问网络、不需要 GPU；integration smoke 则用 `shutil.which` 找已安装的 `mlinfra`，在临时目录运行 `--version`、`config validate` 和 `python -m mlinfra.cli`，超时 15 秒。

**可能的追问**：为什么 smoke test 没安装就失败而不是 skip？——`test_installed_cli` 断言 `executable is not None`，并提示 “Install mlinfra before running the CLI smoke test”；项目把安装视为测试前提。哪些测试是平台特定的？——Windows anchor 两个参数在 POSIX 跳过；Windows 内存测试通过 monkeypatch 在任何平台都能跑。

**当前项目尚未覆盖的部分**：没有真实文件系统权限/符号链接/UNC 测试；没有 Docker 内测试；没有覆盖率阈值 gate；测试数量本身不是质量指标。

### Q23. 99% statement coverage 能证明什么，不能证明什么？

**面试官考察点**：是否理解覆盖率的边界，是否会把它当成正确性证明。

**结合项目代码的回答**：本次 v0.1.0 验证运行的 coverage 报告显示 212 条 statement、3 条未覆盖、总计 99%；未覆盖的是 `src/mlinfra/cli.py:48` 的 `if __name__ == "__main__"` 保护，以及 `src/mlinfra/environment.py:79,81` 的平台分派行（测试在 `main()` 场景里直接 monkeypatch 了 `_available_memory`，没有走真实平台分支）。这说明覆盖率能证明“大部分代码行在测试中被执行过”，能帮助发现明显死代码或漏测路径；但它不能证明行为正确，也不能证明所有平台分支都执行过。具体缺口包括：line coverage 不是 branch coverage；subprocess/ctypes 被 mock，真实驱动行为未验证；Docker 未验证；没有真实 GPU；没有并发/多进程测试；没有性能或大数据量测试。

**可能的追问**：为什么不再追求 100%？——`__main__` guard 和平台分派通常需要额外构造；更重要的是补行为测试，而不是为了数字写无意义断言。覆盖率能发现什么？——例如新增异常分支没测试、重构后某些路径失效；但它对“断言是否有效”无感知。

**当前项目尚未覆盖的部分**：没有 `--cov-branch`、没有覆盖率阈值、没有把多个 matrix job 的 coverage 合并；99% 是本地数据，不能替代 CI artifact 的实际结果。

### Q24. 为什么 CI 同时测 Windows/Ubuntu 和 Python 3.11/3.12？

**面试官考察点**：是否理解跨平台/多版本矩阵的实际收益，而不是盲目堆矩阵。

**结合项目代码的回答**：`.github/workflows/ci.yml` 的 matrix 是 `os: [ubuntu-latest, windows-latest]` × `python-version: ['3.11', '3.12']`，共 4 个 job，`fail-fast: false` 让某个组合失败时其他组合仍继续，便于看到完整问题。跨 OS 的必要性来自代码里的平台差异：`paths.py` 的 Windows anchor 规则和测试跳过、`environment.py` 的 `GlobalMemoryStatusEx` 与 `/proc/meminfo` 分支、以及 editable 安装对 Windows 非 ASCII 路径/locale 的敏感性。Python 版本方面，`pyproject.toml` 声明 `>=3.11,<3.13`；代码使用 3.11 才有的 `StrEnum` 和 `logging.getLevelNamesMapping()`，所以 3.11 是 baseline，3.12 用于验证前向兼容，3.13 未声明也未测试。CI 每个 job 执行 `pip install -e ".[dev]"`、`ruff check .`、`pytest -v --cov=mlinfra --cov-report=term-missing --cov-report=xml`，并上传对应 `coverage-<os>-py<version>` artifact。

**可能的追问**：为什么不测 3.10？——`StrEnum` 和 `getLevelNamesMapping` 在 3.10 不存在，支持 3.10 需要改代码；项目明确以 3.11 为 baseline。为什么 lint 单独一个 workflow？——`lint.yml` 只在 Ubuntu/3.11 跑 `ruff check .` 和 `ruff format --check .`，把格式/静态检查与 4 个测试矩阵分开，减少重复；Ruff 配置为 `line-length = 100`、`target-version = "py311"`、`select = ["E", "F", "I", "UP"]`，覆盖基础错误、import 排序和 pyupgrade 风格。矩阵能证明 Linux 生产环境吗？——不能完全，`ubuntu-latest` 不是生产镜像，也没有容器内验证。

**当前项目尚未覆盖的部分**：没有 macOS、没有 3.13、没有 PyPy；没有 Docker build/run job；没有真实 GPU runner；没有 nightly 或依赖升级矩阵。

### Q25. GitHub Actions 在本项目里起了什么作用？还有哪些没验证？

**面试官考察点**：是否理解 CI 的价值与边界，能否诚实报告验证状态。

**结合项目代码的回答**：两个 workflow 都在 `push` 和 `pull_request` 触发，权限仅 `contents: read`。`ci.yml` 提供干净、可重复的 Ubuntu/Windows 环境，执行 editable 安装、Ruff、pytest 和 coverage XML 上传；`lint.yml` 单独做 `ruff check` 与 `ruff format --check`。价值在于：跨平台矩阵自动复现路径/平台差异，PR 阶段就能发现失败，coverage artifact 可按 OS/Python 版本追溯，`fail-fast: false` 保留全部失败信息。边界也要说清楚：CI 安装的是 editable 包，不验证 wheel 发布物；没有 Docker build/run；没有真实 GPU，`nvidia-smi` 相关测试都是 mock；没有覆盖性能、数据集或训练。`Dockerfile` 虽然存在（`python:3.11-slim`、非 root 用户、`pip install .`、`ENTRYPOINT ["mlinfra"]`、`CMD ["--help"]`），但当前 Docker build/run **未验证**，不能声称成功；`docs/release-acceptance-checklist.md` 也要求在 Docker engine 不可用时记录错误，等 engine 可达后重跑。

**可能的追问**：CI 全绿是否等于可以发布？——不等于；还要补 wheel-outside-checkout、Docker（engine 可用时）、以及实际运行结果的记录。为什么 coverage 按 job 上传而不是合并？——当前配置就是每个 matrix job 各传一份 `coverage.xml`，没有合并步骤；这是现状，不是已实现的合并策略。CI 结果能现在引用吗？——只能引用配置文件描述的行为；`docs/release-acceptance-checklist.md` 明确要求 GitHub Actions 结果必须实际运行后才能报告。

**当前项目尚未覆盖的部分**：没有 Docker CI、wheel 构建/安装 CI、依赖漏洞扫描、覆盖率阈值、release/publish 流程；没有真实硬件验证。
