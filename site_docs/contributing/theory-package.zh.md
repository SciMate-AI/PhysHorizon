# 添加理论或定理

仓库的外部社区示例包含一个完整、独立注册的包。
其定理从一维定质量冲量平衡出发，证明速度变化绝对值的精确关系。
冲量定律是前提，不是系统自动发现的事实。

在源码检出目录中运行：

```sh
python examples/community_package/run.py --without-lean
physhorizon setup-lean
python examples/community_package/run.py
```

第一次运行报告形式化验证待完成。第二次必须产生真实通过的证书，并通过重放。
无需修改内置目录。示例也有自己的 `pyproject.toml`：可以用
`python -m pip install --no-deps -e examples/community_package` 独立安装，
然后执行 `physhorizon-community-impulse`。该示例未作为独立包发布到 PyPI。

## 组成部分

1. 选择带命名空间的包 ID 与资源 ID，例如 `community.impulse/velocity_change`。
2. 给出完整量化的 Lean 命题和证明，保留正性、正则性、适用域和建模定律假设。
3. 创建与包内容、定理内容绑定的 `ResourceDescriptor`。
4. 注册返回固定版本 `Bundle` 的构造器。
5. 在 `Registry` 中显式注册适配器和实际检查器。
6. 调用 `evaluate(bundle, registry)` 和 `replay(bundle, assessment, registry)`。
7. 添加拒绝用例并说明范围，为复用的证明或科学代码提供许可证信息。

注册使用调用者维护的 Python 代码。JSON 不能选择任意导入或执行证明源码。
资源搜索把命中标为尚未检查，只有实际检查器提供证据。

一个普通的小型 Python 发行包就可以独立打包这些模块。
自动安装、远程插件发现和任意第三方 Lean 模块解析尚未实现。
该示例有意使用已安装的形式化环境，以及自包含的命题和证明包装。
