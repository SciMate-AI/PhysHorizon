# 发布流程

公开源码位于 [SciMate-AI/PhysHorizon](https://github.com/SciMate-AI/PhysHorizon)。
双语文档托管于 [scimate-ai.github.io/PhysHorizon](https://scimate-ai.github.io/PhysHorizon/)。
运行 `python -m pip install physhorizon` 安装已发布的包。
发布元数据见 [PyPI](https://pypi.org/project/physhorizon/)。

## 本地验证

```sh
python -m pip install -e '.[dev,docs]'
python tools/check_release.py
python tools/smoke_wheel.py dist/physhorizon-0.19.0-py3-none-any.whl
mkdocs build --strict
PHYSHORIZON_REQUIRE_LEAN=1 python -m unittest discover -s tests -v
python tools/check_design.py
```

wheel 测试在新环境中安装，并从源码目录之外运行。
检查包括附带的 Lean 源码、schema、资源准备、无后端行为，以及在指定后端就绪时
进行的实际证明。wheel 和源码包都不包含教材扫描件或本地构建、依赖缓存。

## 发布

1. 审查精确发布工件与版本，确认仓库权限、许可证、包名可用性和 CI 通过。
2. 将已审查源码推送到公开的 SciMate-AI/PhysHorizon，保持 GitHub Pages 使用 Actions 构建。
3. 在 PyPI 配置指向仓库、`release.yml` 工作流和 `pypi` 环境的 Trusted Publisher。
   如需 TestPyPI，单独配置 `testpypi` 环境。这属于账号设置，不是仓库密钥。
4. 在已审查提交上建立对应版本标签，例如 `v0.19.0`，从该标签运行手动发布工作流。
   发布目标会运行必需后端测试、模块重查和实际 wheel 验证。默认仅验证工件，
   上传需显式选择 TestPyPI 或 PyPI。
5. 确认公开包安装与网站访问成功，再删除尚未发布的提示。

仓库提供工作流，不创建发布者身份，不预占包名，也不从配置文件推断授权。
上传包和对外发布由维护者显式执行。

## 源码工件

wheel 包含 Python 代码、JSON schema、原创 Lean 源码和锁文件。
Lean/Mathlib 依赖单独安装。源码发行包采用显式清单与排除规则。
复用第三方代码时保留其许可证。实际发布后更新 `CITATION.cff`，不虚构论文标识符或 DOI。

## 使用已有 token 在本地发布

获得授权的维护者可以使用 Twine 上传相同的已检查 wheel 和源码包。
可使用系统钥匙串中服务名为 `https://upload.pypi.org/legacy/`、用户名为 `__token__`
的已有凭证，也可通过本地秘密管理机制提供凭证。
不得将 token 写入源码、日志、命令参数或发布工件。

```sh
python tools/check_release.py
python tools/smoke_wheel.py dist/physhorizon-0.19.0-py3-none-any.whl --require-lean
python -m twine upload --non-interactive --username __token__ \
  --repository-url https://upload.pypi.org/legacy/ \
  dist/physhorizon-0.19.0-py3-none-any.whl dist/physhorizon-0.19.0.tar.gz
```

首次被接受的上传会创建 PyPI 项目，无需额外请求创建。
上传后核对远程文件哈希，并在干净环境从公开索引安装。
源码标签应标明精确发布提交。配置完成后也可以使用 Trusted Publishing；
存在工作流文件不代表 PyPI 账号权限已配置。
