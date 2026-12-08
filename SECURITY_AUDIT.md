# Wat Seng 配套速查安全审计

审计日期：2026-12-08。修复分支 `security/zap-hardening`，基准 `34ee501`。测试部署使用本机回环 HTTP，未更改正式站、客户数据或任何外部账号。

## 告警对比

| 等级 | 截图所示基线告警类型数 | 修复后 ZAP |
| --- | ---: | --- |
| 高 | 0 | 未复扫 |
| 中 | 5 | 未复扫 |
| 低 | 5 | 未复扫 |
| 信息 | 4 | 未复扫 |

工作区、下载目录和本地缓存未找到 ZAP HTML、JSON 或中文分析原件。以上仅为截图转录，无法核对规则 ID、证据及受影响 URL，也不能据此宣称告警消除。本机未发现可用的 ZAP、Java 或 Docker，未执行主动测试或修改扫描规则。

## 发现与处置

- **CSP**：正式首页缺少 CSP。候选首页以 HTML meta 启用 CSP，默认拒绝，仅按哈希允许现有脚本、样式和一个固定内联样式属性。图片仅允许本站、现有内嵌图片及 hits.sh 计数图片。禁止表单提交与 base URL 覆盖。本机先用 HTTP Report-Only 验证同一策略，再验证 meta 强制模式。以后修改内联脚本或样式时要同步重算哈希，否则浏览器会阻止运行。
- **防嵌入**：正式首页缺少 frame-ancestors 和 X-Frame-Options。HTML meta 不能实现二者。建议在获批后，选用可设置响应头的反向代理或托管服务，设定 `frame-ancestors 'none'`。
- **CORS**：首页允许任意来源读取。它是公开静态配套目录，未发现敏感 API、登录或数据库连接。公开资源可继续跨域访问；如后续新增敏感接口，应在接口端实施认证及精准来源限制。
- **其他响应头**：首页加入 `strict-origin-when-cross-origin` meta referrer 策略。正式首页已有 HSTS，保留。GitHub Pages 的静态 HTML 无法设置 `X-Content-Type-Options: nosniff` 或 `Permissions-Policy` 响应头，建议在可控响应层添加，并重测。
- **凭据**：检查当前部署源代码和公开数据文件，未匹配常见 GitHub/AWS/私钥等凭据格式。该检查不覆盖全部可能格式或 Git 历史。第三方连接包括 hits.sh 图片及 WhatsApp 跳转。
- **平台 404**：独立检查的 GitHub Pages 404 由 GitHub 返回，现场响应已带 HSTS 和平台 CSP。截图提及的历史 404 告警需拿到原报告再按 URL 对照。

## 测试范围

结果：六组运行全部通过。两个尺寸在三个模式下均显示 848 条配套，测试流程中未捕捉到浏览器错误、网络失败或 CSP 违规。

如获批使用可控响应层，可将同一 CSP 先配置为 `Content-Security-Policy-Report-Only`，确认后切换为正式响应头并加入 `frame-ancestors 'none'`，同时配置 `X-Content-Type-Options: nosniff`、`Permissions-Policy: camera=(), microphone=(), geolocation=()` 与 `Referrer-Policy: strict-origin-when-cross-origin`。若只在代理域应用规则，原 GitHub Pages 地址仍需单独评估。参考 [Cloudflare Pages 自定义响应头](https://developers.cloudflare.com/pages/configuration/headers/) 和 [MDN frame-ancestors](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/frame-ancestors)。

`security/verify.py` 使用 Playwright 和 Edge，在 1366 px 与 390 px 下运行原版、Report-Only 及强制策略。检查开场退出、团数一致、搜索后恢复、目的地面板、试手气按钮及 WhatsApp 目标、页面错误、资源加载失败及 CSP 事件。计数图片使用同 URL 的模拟响应，WhatsApp 链接仅核对目标。未做完整按像素比对、真机测试、逐个外链导航或所有筛选组合。网站未发现登录或数据库，测试未触及客户数据。

## 文件、回滚及发布

- `index.html`：增加 CSP 与 referrer meta。
- `security/verify.py`：本地测试，可运行 `python security/verify.py`。
- `SECURITY_AUDIT.md`：本报告。

当前正式分支未修改。若后续合并后需回滚，可用 `git revert` 撤销安全修复提交，再走正常发布流程。建议暂缓正式部署，先取得原始报告、完成测试部署的 ZAP 被动复扫，并决定如何处理平台响应头。GitHub Pages 非生产分支预览或响应头代理应另行获批。
