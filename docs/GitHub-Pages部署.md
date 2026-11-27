# GitHub Pages部署说明

项目仓库为 [munifufu/ShenlunStudy_js](https://github.com/munifufu/ShenlunStudy_js)，网站入口为 [申论研习室](https://munifufu.github.io/ShenlunStudy_js/)。使用预置的手动工作流，只将网站构建结果发布到Pages。可在 [Actions](https://github.com/munifufu/ShenlunStudy_js/actions/workflows/pages.yml) 查看实际发布状态。

## 1. 准备源码仓库

本项目已建立仓库 `ShenlunStudy_js`，无需重复创建。若要复制到另一个账号，请创建新仓库并把正式源码提交到仓库根目录，确保能看到 `README.md`、`src/`、`data/`、`scripts/` 和 `.github/workflows/pages.yml`。

可以在本地使用Git提交本项目；`.gitignore` 会排除历史归档、缓存、测试导出和旧路径兼容页。也可以先运行 `python scripts/package_release.py`，从 `releases/` 中的 `shenlun-study-v1.0.0-source.zip` 解压得到干净源码，再上传或提交。压缩包本身不要作为唯一仓库内容上传。

若使用命令行，在创建远程仓库后运行以下命令；请替换最后一行前的远程地址：

```bash
git init -b main
git add .
git commit -m "Prepare v1.0.0 study materials and site"
git remote add origin https://github.com/YOUR_ACCOUNT/shenlun-study.git
git push -u origin main
```

以上初始化命令仅适用于新复制的项目；本项目已有仓库时不要重复执行。日常更新使用 `git add`、`git commit` 和 `git push`，再手动运行发布工作流。

## 2. 启用Pages

进入仓库的 **Settings → Pages → Build and deployment → Source**，选择 **GitHub Actions**。这是GitHub支持的自定义静态站点发布方式。[官方说明](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)

## 3. 手动发布第一版

进入仓库的 **Actions → Publish GitHub Pages → Run workflow**，选择保存源码的分支并运行。

工作流会依次检出源码、安装Python构建依赖、构建网页、核对题库和资料链接、上传 `dist/` 并部署。仅手动触发，不因普通推送自动发布。部署产物只包含 `index.html` 与 `.nojekyll`，不包含源码资料目录、旧版本或本地测试草稿。

成功后使用部署结果显示的URL；普通项目仓库地址通常为 `https://YOUR_ACCOUNT.github.io/REPOSITORY/`。网站所有运行资源都已嵌入HTML，不依赖固定仓库名称或域名。

工作流采用GitHub官方的Pages配置、上传和部署动作，并分别设置构建与部署权限。[自定义工作流说明](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)

## 4. 把本地学习内容带到线上

1. 在原本使用的本地页面中打开“资料与备份”，导出全部草稿备份。
2. 打开新的Pages地址，在同一入口导入JSON备份。
3. 确认初稿、修改稿和摘录恢复后，再继续学习。

本地文件与HTTPS网站属于不同存储环境，浏览器不会自动将草稿搬过去。这个过程不需要把私人草稿提交到GitHub。

## 后续更新

修改 `src/`、`data/` 或 `content/` 后，更新 `VERSION` 和 `CHANGELOG.md`，运行构建与项目检查；把改动提交到仓库，再手动运行同一个发布工作流。

在线部署需要GitHub实际运行才能确认。本地检查会验证题库完整性、相对路径、静态产物及浏览器功能，但不等同于一次成功的远程部署。
