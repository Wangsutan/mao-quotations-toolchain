# 毛主席语录日历

交互式日历界面，浏览《人民日报》1963–1979 年间刊载的《毛主席语录》，并查看原文 PDF。

## 用法

```bash
cd products/calendar_mao_quotes

# 安装依赖（仅 TypeScript 类型定义）
bun install

# 启动服务器
bun run src/server.ts
```

打开浏览器访问 `http://localhost:3000`。

## 功能

- **日历**：按月展示有语录/PDF 的日期（📕=有语录，📄=有PDF）
- **语录**：点击日期查看当天的语录全文及出处
- **PDF**：点击 📄 标记的日期，内嵌阅读器查看原文报纸
- **响应式**：大屏三栏布局，平板/手机自动堆叠

## 项目结构

```
calendar_mao_quotes/
├── src/
│   ├── types.ts      接口定义
│   ├── db.ts         SQLite 查询（按日期/月份）
│   ├── pdf.ts        本地 PDF 文件查找
│   ├── routes.ts     HTTP 路由处理
│   └── server.ts     入口 + 配置
├── public/
│   ├── index.html    HTML 骨架
│   ├── style.css     全部样式
│   └── app.js        Vue 3 前端应用
├── package.json
├── tsconfig.json
└── .gitignore
```

## 数据来源

- 数据库：项目根目录 `maozedong_quotes.db`
- PDF 存档：`sources/人民日报PDF/pdfs_extracted/`
