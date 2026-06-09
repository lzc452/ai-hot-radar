"""
数据校验模块
校验 LLM 分析结果的完整性和有效性
"""


class Validator:
    """分析结果校验器"""

    def validate(self, json_data):
        """
        校验分析结果 JSON
        返回 (is_valid: bool, errors: list[str])
        """
        errors = []

        if not isinstance(json_data, dict):
            return False, ['分析结果不是有效的 JSON 对象']

        # 检查必填字段
        required_fields = ['dailySummary', 'topPicks', 'platformInsights']
        for field in required_fields:
            if field not in json_data:
                errors.append(f'缺少必填字段: {field}')

        # 检查 dailySummary
        if 'dailySummary' in json_data:
            if not isinstance(json_data['dailySummary'], str):
                errors.append('dailySummary 必须是字符串类型')
            elif len(json_data['dailySummary'].strip()) < 10:
                errors.append('dailySummary 内容过短（至少 10 个字符）')

        # 检查 topPicks
        if 'topPicks' in json_data:
            top_picks = json_data['topPicks']
            if not isinstance(top_picks, list):
                errors.append('topPicks 必须是数组')
            else:
                if len(top_picks) == 0:
                    errors.append('topPicks 不能为空数组')
                for i, pick in enumerate(top_picks):
                    if not isinstance(pick, dict):
                        errors.append(f'topPicks[{i}] 必须是对象')
                        continue
                    # 检查 opportunityScore
                    if 'opportunityScore' not in pick:
                        errors.append(f'topPicks[{i}] 缺少 opportunityScore')
                    else:
                        score = pick['opportunityScore']
                        if not isinstance(score, (int, float)):
                            errors.append(f'topPicks[{i}].opportunityScore 必须是数字')
                        elif score < 0 or score > 100:
                            errors.append(f'topPicks[{i}].opportunityScore 必须在 0-100 之间')

        # 检查 platformInsights
        if 'platformInsights' in json_data:
            insights = json_data['platformInsights']
            if not isinstance(insights, dict):
                errors.append('platformInsights 必须是对象')
            else:
                for platform in ['douyin', 'xiaohongshu', 'wechat']:
                    if platform in insights and not isinstance(insights[platform], str):
                        errors.append(f'platformInsights.{platform} 必须是字符串')

        # 检查可选字段（如果存在则校验类型）
        if 'contentAngles' in json_data:
            if not isinstance(json_data['contentAngles'], list):
                errors.append('contentAngles 必须是数组')

        if 'riskNotes' in json_data:
            if not isinstance(json_data['riskNotes'], list):
                errors.append('riskNotes 必须是数组')

        is_valid = len(errors) == 0
        return is_valid, errors
