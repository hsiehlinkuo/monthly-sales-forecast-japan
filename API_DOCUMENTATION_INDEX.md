# API 文档索引

本项目的完整 API 文档已创建完成，以下是所有文档的索引和说明。

---

## 📚 文档列表

### 1. 主要文档

#### [API_DOCUMENTATION.md](./API_DOCUMENTATION.md)
**完整的 API 参考文档**
- 所有接口的详细说明
- 请求/响应示例
- 数据模型定义
- 错误处理说明
- 使用示例（JavaScript/Python）
- 常见问题解答

**适用对象**: 需要详细了解 API 的开发人员

---

#### [API_QUICK_REFERENCE.md](./API_QUICK_REFERENCE.md)
**快速参考指南**
- 快速开始指南
- 常用接口速查
- 前端集成示例
- 关键字段说明

**适用对象**: 需要快速上手的前端开发人员

---

#### [docs/FRONTEND_INTEGRATION_GUIDE.md](./docs/FRONTEND_INTEGRATION_GUIDE.md)
**前端集成完整指南**
- TypeScript 类型定义
- React 集成示例
- Vue 3 集成示例
- 错误处理最佳实践
- 性能优化建议

**适用对象**: 前端开发人员

---

### 2. 测试工具

#### [postman_collection.json](./postman_collection.json)
**Postman 测试集合**
- 可直接导入 Postman
- 包含所有 API 接口
- 预配置的测试用例

**使用方法**: 
1. 打开 Postman
2. 导入此文件
3. 修改变量 `base_url` 和 `store_id`
4. 开始测试

---

## 🚀 快速开始

### 1. 启动 API 服务
```bash
./start_api_extended_timeout.sh
```

### 2. 查看在线文档
访问 http://localhost:8000/docs

### 3. 测试接口
使用 Postman 导入 `postman_collection.json`

---

## 📖 推荐阅读顺序

1. **新手**: API_QUICK_REFERENCE.md → 在线文档 (http://localhost:8000/docs)
2. **前端开发**: API_QUICK_REFERENCE.md → FRONTEND_INTEGRATION_GUIDE.md
3. **深入了解**: API_DOCUMENTATION.md → 相关任务文档

---

**文档版本**: 1.0.0  
**最后更新**: 2026-03-12
