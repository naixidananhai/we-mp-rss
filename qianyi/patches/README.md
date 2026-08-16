# 侵入点补丁

这些补丁针对上游已有文件，只用于提供接入参考。应用前先检查目标文件是否已经发生变化；如果 `git apply --check` 失败，应按 `qianyi.md` 的搜索锚点手动合并，不要强行覆盖文件。

可直接尝试应用的补丁：

- `core-models-init.patch`
- `backend-router.patch`
- `frontend-navbar.patch`
- `frontend-router.patch`

订阅列表页面不提供整文件 patch。请阅读 `article-list-integration.md`，在上游最新的桌面/移动页面中按锚点接入扩展入口。
