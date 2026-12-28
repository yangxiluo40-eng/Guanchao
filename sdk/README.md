# 观潮扩展 SDK 1

本版是声明式 SDK。任何人均可创建、复制、修改并分发清单，无需申请开发者账号或在官方登记。宿主只执行已定义的规则。未开放脚本、任意 HTTP 请求、凭据访问和私有信息流访问。

## 十分钟做一个排序插件

1. 复制 examples/ranking.json，改为自己的唯一小写 id，例如 studio.ml，替换 name、terms 和 weight。
2. 在项目根目录运行以下命令。第一条仅检查格式，第二条会创建新 ZIP。第三条用本地样本调试 JSON 字段映射。
3. 进入「我的信息流 → 扩展中心」。选择本地文件，或在开发者模式粘贴清单。核对权限，安装，再启用。在公开兴趣页核对分数变化。

```sh
python plugin_cli.py sdk/examples/ranking.json
python plugin_cli.py sdk/examples/ranking.json --pack my-plugin.zip
python plugin_cli.py sdk/examples/parser.json --sample sdk/sample.json
```

## 接口

每个清单使用 UTF-8 JSON。必填 api 数字 1、id（小写字母开头，允许数字、点和短横线，3–50 字符）、name、version（三段数字）、type、permissions 和 config。不接受额外字段，参数见 examples。权限数组严格按示例填写。

| type | config | 权限与行为 |
|---|---|---|
| source | url | network:域名，仅手动读取公开 RSS、Atom、静态网页 |
| parser | url、list、title、link | network:域名，公开 JSON 提取。点分隔路径，单点代指根数组，只接受 HTTPS 文章链接 |
| identity | provider、channel | profile.suggest，预填 GitHub 或 GitLab 栏目，须由用户保存和另行授权 |
| ranking | terms、weight | public.read，命中任一词时加 1–100 分，限公开兴趣 |
| ai | instruction | prompt.suggest，须在插件管理中再次启用并确认外发，不接触密钥 |
| notify | terms | public.read 和 desktop.notify，页面打开并允许通知时提醒新增的公共标题 |
| theme | accent | theme.accent，仅修改六位十六进制强调色 |

## 分发与更新

公开发布 JSON 文件即可，也可提供由 1–20 个清单组成的 JSON 数组。支持 GitHub 公开文件的 blob 链接，例如 https://github.com/OWNER/REPO/blob/main/catalog.json 。推荐固定提交并自行核对作者。仅接受直连公网 HTTPS 标准端口，无查询参数、重定向或登录。URL 路径限英文、数字、下划线、点、斜线、波浪线、短横线。JSON 解析插件的 API 地址可用不带扩展名的路径。客户端手动检查订阅，按 id 确认替换并重新启用，不自动升级或执行。未做发布者签名验证。同名插件可被替换，务必核对来源。

本地 ZIP 只允许根目录的 plugin.json，一个文件，解压后至多 32 KiB；上传文件或目录上限 64 KiB。禁止嵌入令牌、私有地址或个人数据。单个解析器最多显示 50 条。扩展状态与订阅保存在当前浏览器，授权读取结果只在页面内存。禁用后不再应用规则，已发出的访问无法撤销。HTML/JSON 来源须遵守网站规则。

新增平台授权需要贡献主程序适配器，审查域名、只读端点、字段白名单及测试。清单不能自设认证服务器。桌面通知不代表邮件或 Telegram 推送。主题仅能修改强调色。


## 3.4 工坊规则

在工坊中把离线示例设为公开，保存并导出即可生成可安装样例。使用 API 1，类型为 `recipe`，权限为 `network:域名`。config 仅含 url、region、mapping。mapping 包含 title、url、author、date、heat，后面三项可为空字符串。区域和字段名对应工坊检测结果，不执行脚本。导入后仅预填，用户确认检测和保存后生成独立规则。
