# 开发与评审

## 本地命令

```sh
python -m pip install -e '.[dev,docs]'
python -m unittest discover -s tests -v
python tools/check_release.py
mkdocs build --strict
python tools/check_tutorials.py
```

修改形式化内容需要实际验证：

```sh
physhorizon setup-lean
PHYSHORIZON_REQUIRE_LEAN=1 python -m unittest discover -s tests -v
python tools/check_lean.py
```

普通测试在没有 Lean 时可能跳过实际后端用例。
必需后端的测试必须报错，不能悄悄跳过。

## 与工件绑定的实验报告

`python tools/check_design.py` 检查可重建示例和已存档实验的绑定。
运行时或形式化源码变化会使旧报告过期。需要重建示例、实际重跑
`tools/experiment_*.py` 下受影响的实验，并使用四球示例自己的执行器刷新存档。
不要为旧的证明声明伪造新摘要，也不要改写无关的历史进度。

## 公开文档

双语网站位于 `site_docs/`。英文页面使用 `name.md`，简体中文使用 `name.zh.md`。
两种语言的结构、适用范围和代码示例应同步维护。
语言菜单打开当前页面的另一语言版本；既有英文 URL 保持不变，中文页面位于 `/zh/`。

教程使用简短、可运行的示例，并说明尚未支持的情形。
`mkdocs build --strict` 检查导航和链接；
`python tools/check_translations.py` 检查翻译覆盖、共享代码、仓库标签及生成的语言链接。
根目录工程规格保留详细历史。公开 API 变化要同步更新规格和两种语言的公开页面。

## 贡献评审

Pull Request 应说明物理问题、形式化命题、选定视域、变更接口、实际验证和局限。
广泛抽象需要具体用例支撑。测试替身、描述符、哈希、仿真退出码或能力声明不能称为
形式化证明。
