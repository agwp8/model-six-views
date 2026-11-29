# 安全策略

## 报告漏洞

请**不要**通过公开 issue 报告安全问题。

请使用 GitHub 的[私密漏洞报告](https://docs.github.com/zh/code-security/security-advisories/guidance-on-reporting-and-writing/privately-reporting-a-security-vulnerability)功能：
进入仓库的 **Security** 标签页 → **Report a vulnerability**。

请在报告中包含：

- 复现步骤
- 受影响版本（Release 版本号或 commit）
- Python 版本与操作系统
- 如可能，提供最小复现文件

## 适用范围

以下情形属于本项目关注范围：

- 恶意构造的模型文件导致任意代码执行或越界内存访问
- 解析过程中触发非预期的文件写入或删除
- 打包产物中出现非预期的网络行为

以下不属于本项目范围：

- 第三方依赖（numpy、Pillow、Assimp）自身的安全问题，请上报给上游项目
- 用户运行来源不明的模型文件所造成的后果

## 响应时间

维护者为个人开发者，通常在 7 天内回复。修复版本会在后续 Release 中说明。
