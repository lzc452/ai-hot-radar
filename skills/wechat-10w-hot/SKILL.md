# 公众号 10w+ 爆款文章推荐 Skill

## 概述
搜索微信公众号平台上与 AI 相关的热门文章，按阅读数倒序排列，获取 10w+ 爆文数据。

## 使用场景
- 查找 AI 领域的公众号爆文
- 分析公众号平台上的 AI 内容传播趋势
- 获取高阅读量文章的完整互动数据

## API 参数
- **接口地址**: https://redfox.hk/story/api/gzhData/searchArticle
- **请求方法**: POST
- **请求头**: X-API-KEY 认证
- **请求体**:
  - keyword: 搜索关键词
  - offset: 分页偏移量
  - sortType: 排序方式（_4 按阅读数倒序，_2 按发布时间倒序）

## 响应字段
- title: 文章标题
- author: 作者
- readCount: 阅读数
- likeCount: 点赞数
- commentCount: 评论数
- shareCount: 分享数
- publishTime: 发布时间
- workUrl: 文章链接

## 关键词配置
- AI工具
- AI编程
- AI智能体
- Agent
- 大模型

## 数据量
每次采集每个关键词的热门文章，合并去重后取 Top 5
