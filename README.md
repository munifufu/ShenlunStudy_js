# 申论研习室

**五步作答 · v1.3.0 · 江苏申论真题学习工具**

[在线学习](https://munifufu.github.io/ShenlunStudy_js/) · [GitHub仓库](https://github.com/munifufu/ShenlunStudy_js)

选一道真题，按「审题定标 → 精读解构 → 加工转化 → 示范作答 → 举一反三」练习。每道题都能从要点跳回材料原段，写完还能换一道同类真题检验自己的读法。

第一次可以练 2026 年 A 卷第 2 题。先拆开标准的三个比喻，再把材料中的行业行动转成政府履职表达。完整过程见[五步作答与题型迁移](content/handbook/五步作答与题型迁移.md)。32 道有同题回忆的真题另附[考场写法与材料对读](content/handbook/考场回忆对读.md)。

**本地使用：** 用浏览器打开根目录 [index.html](index.html)，或双击 [开始学习.cmd](开始学习.cmd)。日常使用无需安装依赖、启动服务或联网。

## 当前内容

| 范围 | 题数 | 讲解情况 |
| --- | ---: | --- |
| 2016—2026 江苏 A 卷 | 44 | 含小题与原有作文；44题均有材料推导，20道另附精讲 |
| 2016—2025 江苏 B 卷 | 31 | 仅小题；原题、对应材料、逐题材料推导与题库解析 |
| 2016—2025 江苏 C 卷 | 30 | 仅小题；原题、对应材料、逐题材料推导与题库解析 |

105题共346个核心要点。在「加工转化」中，可看整题组织顺序，逐点定位原文，跟着阅读线索、提炼理由和落笔示例练习。另有20道代表题精讲。B、C卷收录小题，包含2022年B卷的200字短评。可按卷别、年份和题型筛题，摘录材料、保存草稿、导出笔记及恢复备份。

2026年新增4题（含作文），来自用户提供的回忆版OCR整理稿，尚未核验原扫描件。四题均有树状路线、材料推导和教学示范；[来源与原参考答案疑点](data/papers/a/2026/README.md)单独说明。旧题和草稿格式保持兼容。

## 目录

```text
.
├── index.html                 浏览器直接打开的完整网站
├── 开始学习.cmd               Windows启动入口
├── VERSION                    当前版本号
├── src/                       网页模板、交互与样式
├── data/
│   ├── papers/a/              A卷真题、图片与来源清单
│   ├── papers/bc/             B/C卷小题与筛选记录
│   └── teaching/              材料推导、题目标题与教学索引
├── content/
│   ├── lessons/               20个独立精讲章节
│   ├── methods/a/             A卷40题逐题解题方法
│   └── handbook/              学习讲义、合订本、技巧来源
├── docs/                      使用、维护和GitHub Pages部署说明
├── scripts/                   构建、采集、检查、打包脚本
├── tests/                     浏览器功能验证
└── .github/workflows/pages.yml 手动触发的GitHub Pages部署配置
```

`dist/` 是自动生成的网站发布目录，只有网站文件；`.local/` 保存本地缓存和测试记录，`archive/` 保存早期版本，`releases/` 保存导出压缩包。这些目录不进入Git版本控制。旧 `申论学习工具/` 目录仅保留本地迁移入口，不进入发布包。

## 从哪里开始

- 学习：[使用说明](docs/使用说明.md) · [精讲章节目录](content/lessons/README.md)
- 查题：[A卷40题速查](content/methods/a/40题速查表.md) · [B/C卷小题索引](data/papers/bc/小题索引.md)
- 查资料：[A卷来源说明](data/papers/a/README.md) · [B/C卷来源说明](data/papers/bc/README.md) · [资料来源与归属](NOTICE.md)
- 后续上线：[GitHub Pages部署说明](docs/GitHub-Pages部署.md)
- 继续开发：[维护与构建说明](docs/维护与构建.md) · [版本记录](CHANGELOG.md)

## 重新构建

使用Python 3.10及以上版本。在项目根目录运行：

```bash
python -m pip install -r requirements.txt
python scripts/build.py
python scripts/check_project.py
```

构建会同时更新根目录 `index.html` 和 `dist/index.html`；无需重新联网采集真题。不要直接编辑生成的HTML，网页修改写在 `src/`，题目与讲义修改写在 `data/`、`content/`。

## 后续发布

本项目使用GitHub Pages发布。源码更新后，手动运行 `Publish GitHub Pages` 工作流，重新构建并仅上传 `dist/`。具体步骤见部署说明；工作流成功后可从上方“在线学习”进入。

本地文件、不同域名和不同浏览器之间不会自动同步草稿。切换到新入口或未来线上地址前，先在旧入口导出备份，再在新入口导入。原题ID和草稿格式保持兼容。

原卷为第三方题库整理版本；参考答案与教学示范不等同于官方标准答案或评分细则。项目保留来源链接及版本记录。
