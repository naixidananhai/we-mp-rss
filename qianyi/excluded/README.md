# 排除项

以下文件不属于公众号分类迁移，不能从原项目复制到上游：

- `driver/playwright_driver.py`
  - 本地 Chrome/Playwright 运行配置
- `web_ui/.env.development`
  - 本地开发 API 代理配置
- `static/weread_qrcode.png`
  - 运行时生成的二维码文件

如果目标项目需要这些能力，应单独评估，不要把它们和分类迁移混合提交。
