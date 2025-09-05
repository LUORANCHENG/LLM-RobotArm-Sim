"""
大模型接口模块

本模块实现与DeepSeek大模型的交互，用于：
1. 解析自然语言指令
2. 分解复杂任务为基本动作
3. 处理执行反馈
"""

import os
import json
import re
from openai import OpenAI
import argparse

class LLMInterface:
    """大模型接口类，负责与DeepSeek API通信"""

    def __init__(self, api_key=None):
        """初始化大模型接口
        
        参数:
            api_key: DeepSeek API密钥，如果为None则尝试从环境变量获取
        """

        # 如果未提供API密钥，尝试从环境变量获取
        if api_key is None:
            api_key = os.environ.get("DEEPSEEK_API_KEY")

        if api_key is None:
            print("警告: 未提供DeepSeek API密钥，请通过参数传入或设置DEEPSEEK_API_KEY环境变量")

        # 初始化OpenAI客户端，使用DeepSeek的API端点
        self.client = OpenAI(
            api_key=api_key,
            base_url="https://api.deepseek.com"
        )

        # 存储对话历史
        self.conversation_history = [
            {"role": "system", "content": self._get_system_prompt()}
        ]
    
    def _get_system_prompt(self):
        """获取系统提示词，定义大模型的行为和能力"""
        return """你是一个具身智能机械臂控制助手，能够理解自然语言指令并将其转换为机械臂可执行的操作序列。

你的能力包括：
1. 理解用户关于物体操作的指令（如抓取、放置、移动等）
2. 将复杂任务分解为简单的基本动作序列
3. 根据场景和任务描述规划合适的执行顺序
4. 考虑物理约束、物体尺寸和安全因素

可用的基本动作包括：
- open_gripper(): 打开夹爪
- close_gripper(): 关闭夹爪
- move_to_position(x, y, z): 移动到指定位置
- move_above_position(x, y, z, height=0.2): 移动到指定位置上方
- grasp_at_position(x, y, z): 在指定位置执行抓取
- place_at_position(x, y, z): 在指定位置放置物体

场景中有这些物体：
- 红色方块：位置在[0.4, 0.3, 0.06]，尺寸为[0.04, 0.04, 0.12]米（宽x长x高）
- 绿色方块：位置在[0.2, -0.3, 0.04]，尺寸为[0.04, 0.04, 0.08]米（宽x长x高）
- 蓝色方块：位置在[0.6, 0.1, 0.07]，尺寸为[0.04, 0.04, 0.14]米（宽x长x高）
- 桌面：中心位置在[0.56, 0, -0.025]，尺寸为[0.8, 0.8, 0.05]米（宽x长x高）

请在规划动作序列时考虑以下因素：
1. 物体的尺寸和高度差异，确保抓取点和放置点合适
2. 抓取时需要考虑物体顶部的位置，而不仅仅是中心位置
3. 为避免碰撞，移动到物体上方时应保持适当的高度（默认0.2米）
4. 不同尺寸的物体在堆叠时需要考虑稳定性和平衡性

请以JSON格式输出动作序列，格式为：
{
    "plan": "任务执行计划的描述",
    "actions": [
        {"action": "动作名称", "params": {"参数名": 参数值}},
        ...
    ]
}

只输出JSON，不要有任何其他解释性文字，不要使用```json或```等代码块标记。
"""
    def _extract_json_from_text(self, text):
        """从文本中提取JSON部分
        
        处理可能带有Markdown代码块标记的情况
        
        参数:
            text: 包含JSON的文本
            
        返回:
            str: 提取出的JSON字符串
        """
        # 移除可能存在的Markdown代码块标记
        # 匹配 ```json 开头和 ``` 结尾的模式
        json_pattern = r'```(?:json)?(.*?)```'
        match = re.search(json_pattern, text, re.DOTALL)

        if match:
            # 提取代码块内的内容
            return match.group(1).strip()
        
        # 如果没有代码块标记，直接返回原文本
        return text.strip()
    
    def parse_instruction(self, instruction):
        """解析用户指令，返回执行计划
        
        参数:
            instruction: 用户的自然语言指令
            
        返回:
            dict: 包含计划和动作序列的字典
        """

        # 将用户指令添加到对话历史
        self.conversation_history.append({"role": "user", "content": instruction})

        try:
            # 调用DeepSeek API
            response = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=self.conversation_history,
                stream=False
            )

            # 获取模型回复
            reply = response.choices[0].message.content

            # 将模型回复添加到对话历史
            self.conversation_history.append({"role": "assistant", "content": reply})

            # 提取JSON部分
            json_str = self._extract_json_from_text(reply)

            # 解析JSON回复
            try:
                action_plan = json.loads(json_str)
                return action_plan
            except json.JSONDecodeError as e:
                print(f"错误: 无法解析为JSON格式: {str(e)}")
                print(f"问题文本: {json_str}")
                return None
            
        except Exception as e:
            print(f"调用大模型API时出错: {str(e)}")
            return None
    
    def provide_feedback(self, feedback):
        """向大模型提供执行反馈
        
        参数:
            feedback: 任务执行的反馈信息
        """
        # 将反馈添加到对话历史
        self.conversation_history.append({"role": "user", "content": f"执行反馈: {feedback}"})


def test_llm_interface():
    """测试大模型接口功能"""

    # 初始化大模型接口
    llm = LLMInterface()
    
    # 测试指令解析
    test_instruction = "抓取红色方块并放在蓝色方块旁边"
    print(f"测试指令: {test_instruction}")
    
    action_plan = llm.parse_instruction(test_instruction)
    print(type(action_plan))
    if action_plan:
        print("\n解析结果:")
        print(json.dumps(action_plan, ensure_ascii=False, indent=2))
    
        # 提供执行反馈
        llm.provide_feedback("成功抓取了红色方块，并将其放置在蓝色方块旁边")
    
    # 测试另一条指令
    test_instruction2 = "将所有的方块按颜色顺序从左到右排列"
    print(f"\n测试指令: {test_instruction2}")
    
    action_plan2 = llm.parse_instruction(test_instruction2)
    if action_plan2:
        print("\n解析结果:")
        print(json.dumps(action_plan2, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    test_llm_interface()

    
