# 抖音热门作品搜索 Skill

## 概述
搜索抖音平台上与指定关键词相关的热门视频作品，获取完整的互动数据。

## 使用场景
- 查找 AI 相关的热门抖音视频
- 分析抖音平台上的 AI 内容趋势
- 获取特定话题的抖音热度数据

## API 参数
- **接口地址**: https://redfox.hk/story/api/douyinData/searchWork
- **请求方法**: POST
- **请求头**: X-API-KEY 认证
- **请求体**:
  - keyword: 搜索关键词
  - offset: 分页偏移量
  - count: 每页数量

## 详情补全
搜索后使用 queryWork 接口补全作品详情：
- **接口地址**: https://redfox.hk/story/api/douyinData/queryWork
- 获取完整点赞数、评论热词、封面图、作者信息

## 关键词配置
- AI

## 数据量
每次采集 5 条热门作品
