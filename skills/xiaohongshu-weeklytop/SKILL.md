# 小红书七日爆款笔记 Skill

## 概述
搜索小红书平台上近7天内与 AI 相关的爆款笔记，覆盖多个垂直分类。

## 使用场景
- 查找 AI 相关的小红书爆款笔记
- 分析小红书平台上的 AI 内容趋势
- 获取高互动量的笔记数据

## API 参数
- **接口地址**: https://redfox.hk/story/api/xhsData/searchNote
- **请求方法**: POST
- **请求头**: X-API-KEY 认证
- **请求体**:
  - keyword: 搜索关键词
  - offset: 分页偏移量
  - count: 每页数量

## 关键词配置
- AI工具
- AI编程
- AI智能体
- Agent
- 大模型

## 数据量
每次采集每个关键词的爆款笔记，合并去重后取 Top 5
