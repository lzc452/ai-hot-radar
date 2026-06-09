"""
AI 热点雷达 - 每日运行主入口脚本
按顺序执行：加载配置 → 采集数据 → LLM分析 → 校验 → 生成站点
"""
import sys
import time
from datetime import datetime
from pathlib import Path

# 确保项目根目录在 sys.path 中
sys.path.insert(0, str(Path(__file__).parent))

import config
from collectors.redfox_collector import RedFoxCollector
from collectors.llm_analyzer import LlmAnalyzer
from collectors.validator import Validator
from site_builder import SiteBuilder


def _log(msg):
    """打印带时间戳的日志"""
    ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f'[{ts}] [Main] {msg}')


def main():
    """主流程"""
    start_time = time.time()
    _log('=' * 60)
    _log('AI 热点雷达 - 开始执行每日采集任务')
    _log('=' * 60)

    # ==========================================
    # 1. 加载并校验配置
    # ==========================================
    _log('步骤 1/5: 加载配置')
    ok, errors = config.validate_config()
    if not ok:
        for err in errors:
            _log(f'配置警告: {err}')
    # 即使配置不完整也继续执行，LLM 部分会降级

    # ==========================================
    # 2. 采集数据
    # ==========================================
    _log('步骤 2/5: 开始采集数据')
    collector = RedFoxCollector(api_key=config.REDFOX_API_KEY)
    data = collector.collect_all()

    # 检查采集结果
    total_items = (len(data.get('douyin', []))
                   + len(data.get('xiaohongshu', []))
                   + len(data.get('wechat', [])))
    _log(f'采集完成: 共 {total_items} 条数据')

    if total_items == 0:
        _log('警告: 所有平台均未采集到数据，将继续执行但结果可能不完整')

    for platform in ['douyin', 'xiaohongshu', 'wechat']:
        count = len(data.get(platform, []))
        if count == 0:
            _log(f'警告: {platform} 返回 0 条数据')
        else:
            _log(f'  {platform}: {count} 条')

    if data.get('errors'):
        for err in data['errors']:
            _log(f'采集错误: [{err["platform"]}] {err["error"]}')

    # ==========================================
    # 3. LLM 分析
    # ==========================================
    _log('步骤 3/5: 开始 LLM 分析')
    analyzer = LlmAnalyzer(
        api_key=config.LLM_API_KEY,
        base_url=config.LLM_BASE_URL,
        model=config.LLM_MODEL,
    )
    analysis = analyzer.analyze(data)
    _log('LLM 分析完成')

    # ==========================================
    # 4. 校验分析结果
    # ==========================================
    _log('步骤 4/5: 校验分析结果')
    validator = Validator()
    is_valid, validation_errors = validator.validate(analysis)
    if is_valid:
        _log('分析结果校验通过')
    else:
        for err in validation_errors:
            _log(f'校验警告: {err}')
        _log('分析结果存在校验问题，但将继续生成站点')

    # ==========================================
    # 5. 生成站点
    # ==========================================
    _log('步骤 5/5: 生成站点文件')
    builder = SiteBuilder()
    json_data = builder.build(data, analysis, output_dir=config.DIST_DIR)
    _log('站点生成完成')

    # ==========================================
    # 完成
    # ==========================================
    elapsed = time.time() - start_time
    _log('=' * 60)
    _log(f'任务完成! 耗时 {elapsed:.1f} 秒')
    _log(f'输出目录: {config.DIST_DIR}')
    _log('=' * 60)

    return 0


if __name__ == '__main__':
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        _log('用户中断执行')
        sys.exit(130)
    except Exception as e:
        _log(f'执行异常: {e}')
        import traceback
        traceback.print_exc()
        sys.exit(1)
