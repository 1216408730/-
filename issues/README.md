# Issue 正文（纯文本，直接复制）

这个文件夹里是 8 个 Issue 的正文，**一个文件对应一个 Issue**，纯文本、没有 Markdown 符号，
复制到 GitHub 的 New issue 正文框里即可。

## 最简单的用法（不用在网页里翻找）

1. 打开仓库页 → `Issues` → `New issue`（此时正文框是空的）
2. **保持这个页面不动**，用资源管理器打开本文件夹
3. 双击对应编号的 txt（会用记事本打开）
4. `Ctrl + A` 全选 → `Ctrl + C` 复制
5. 回到 GitHub 页面，点正文框 → `Ctrl + V` 粘贴
6. 填标题（见下表）→ 右侧 Assignees 选负责人 → `Create`
7. 建完点 `Close issue`

## 标题对照表

| 文件 | 标题 | 负责人 |
|---|---|---|
| 01_设备离线时应禁止远程开关.txt | 设备离线时应禁止远程开关 | 胡文阔 |
| 02_新增设备时校验房间归属.txt | 新增设备时校验房间归属 | 胡文阔 |
| 03_统一近7天为自然日口径.txt | 统一"近 7 天"为自然日口径 | 张钊洋 |
| 04_分时电价按峰谷平计算.txt | 分时电价按峰谷平计算 | 张钊洋 |
| 05_异常用电阈值定为日均1.6倍.txt | 异常用电阈值定为日均 1.6 倍 | 宋俊杰 |
| 06_优化建议数量过多需收敛.txt | 优化建议数量过多需收敛 | 宋俊杰 |
| 07_start.bat在中文路径下卡死.txt | start.bat 在中文路径下卡死 | 刘昌雨 |
| 08_报告需补充UML图.txt | 报告需补充 UML 图 | 刘昌雨 |

## 一键创建（可选，需要 GitHub CLI）

如果装了 GitHub CLI 并完成 `gh auth login`，可以在仓库根目录执行：

```powershell
.\tools\create_issues.ps1
```

会自动创建 8 个 Issue（不自动指派，创建后在网页上指派即可）。

安装与登录：

```powershell
winget install GitHub.cli
gh auth login          # 选 GitHub.com → HTTPS → 浏览器登录
```
