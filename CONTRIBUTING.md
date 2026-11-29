# 贡献指南

感谢你考虑为本项目贡献代码。提交前请阅读以下内容。

## 提交问题

- 使用 [issue 模板](.github/ISSUE_TEMPLATE) 提交，不要直接开空白 issue
- 附上模型格式、操作系统版本、完整报错文本
- 若问题与具体模型有关，请说明模型来源类型即可，**不要上传受版权保护的模型文件**

## 提交代码

1. Fork 仓库并新建分支：`git checkout -b fix/描述`
2. 保持改动聚焦，一个 PR 只解决一件事
3. 提交前自测：

```bash
python views.py 任意模型.obj -size 300
```

4. 提交信息使用 [约定式提交](https://www.conventionalcommits.org/)：

```
feat: 新增 -turntable-axis 参数
fix: 修正 -up y 时的镜像方向
docs: 补充 GBK 编码说明
```

## 代码风格

- Python 3.9+，无类型标注要求，但保持可读
- 不引入新的第三方依赖，除非有充分理由
- 新增参数必须同步更新三处：`views.py` 的 `CFG`、`PARAM_TABLE`、`README.md` 的参数表

## 许可

提交即表示你同意以本项目的 Apache License 2.0 发布你的贡献，并依据该许可第 5 条就其贡献授予专利许可。
