# 安装

## 安装 Python 包

需要 Python 3.9 或更新版本。Python 核心没有第三方运行时依赖。
Lean 安装流程首先支持 Linux 和 macOS。Windows 可运行 Python 核心；
完整形式化验证建议使用这里介绍的 WSL 路径。

从 [PyPI](https://pypi.org/project/physhorizon/) 安装已发布的包：

```sh
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows: .venv\Scripts\activate
python -m pip install physhorizon
physhorizon doctor
```

也可从当前公开源码安装：

```sh
git clone https://github.com/SciMate-AI/PhysHorizon.git
cd PhysHorizon
python -m pip install -e .
physhorizon doctor
```

开发和在本地构建文档所需的额外依赖：

```sh
python -m pip install -e '.[dev,docs]'
```

## 启用形式化验证

```sh
physhorizon setup-lean
physhorizon doctor
```

安装流程准备锁定的工具链、检出精确依赖修订、下载 Mathlib 缓存并构建 PhysHorizon。
需要 Git，下载和构建可能占用较多空间与时间。不会修改默认 Lean 工具链或 shell 配置。

源码检出使用自己的 `lean/` 目录。wheel 包含项目 Lean 源码与锁文件，并在按内容版本
区分的用户缓存中创建可写项目。不会将编译文件写入 site-packages，也不附带 Mathlib、
教材扫描件或预先信任的证书。

```sh
# Rebuild an already provisioned project without an intentional download.
physhorizon setup-lean --build-only

# Choose a writable verification project.
physhorizon setup-lean --project /absolute/path/to/verification
export PHYSHORIZON_LEAN_PROJECT=/absolute/path/to/verification
physhorizon doctor
```

`PHYSHORIZON_CACHE_DIR` 更改 wheel 缓存根目录。
`PHYSHORIZON_LEAN_PROJECT` 为后续调用指定验证项目。
已有源码或依赖修订与锁不一致时，系统拒绝使用，不覆盖本地内容。

## 理解后端状态

`doctor` 报告版本、路径和就绪状态，不下载或构建。
后端未就绪时，证明维度保持 `pending`。请显式执行安装后重试。
退出码为零只表示命令已执行；数学结论是否通过需要查看 assessment 中的判定。

## 在本地构建教程

```sh
python -m pip install -e '.[docs]'
mkdocs serve
mkdocs build --strict
```
