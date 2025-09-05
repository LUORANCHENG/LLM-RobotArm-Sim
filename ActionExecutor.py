"""
动作执行器模块

本模块负责执行大模型生成的动作序列，连接大模型接口和机械臂控制模块。
"""

import time
import queue
from RobotArmControl import RobotArmControl

class ActionExecutor:
    """动作执行器类，负责将大模型生成的动作转换为机械臂控制指令"""
    
    def __init__(self, robot_control):
        """初始化动作执行器
        
        参数:
            robot_control: 机械臂控制器实例
        """
        self.robot_control = robot_control
        
        # 可执行的动作映射到控制器方法
        self.action_mapping = {
            "open_gripper": self._execute_open_gripper,
            "close_gripper": self._execute_close_gripper,
            "move_to_position": self._execute_move_to_position,
            "move_above_position": self._execute_move_above_position,
            "grasp_at_position": self._execute_grasp_at_position,
            "place_at_position": self._execute_place_at_position
        }
        
        # 创建动作队列
        self.action_queue = queue.Queue()
        
        # 执行状态
        self.is_executing = False
        self.execution_feedback = None
    
    def add_actions(self, action_plan):
        """添加动作序列到队列
        
        参数:
            action_plan: 包含计划和动作序列的字典
        """
        if "actions" not in action_plan or not action_plan["actions"]:
            print("未找到可执行的动作")
            return False
        
        # 将动作序列添加到队列
        for action_item in action_plan["actions"]:
            self.action_queue.put(action_item)
        
        return True
    
    # def execute_next_action(self):
    #     """执行队列中的下一个动作
        
    #     返回:
    #         dict: 执行结果，包含success和message字段
    #         None: 如果队列为空
    #     """
    #     if self.action_queue.empty():
    #         return None
        
    #     # 获取下一个动作
    #     action_item = self.action_queue.get()
    #     action_name = action_item.get("action")
    #     params = action_item.get("params", {})
        
    #     print(f"执行: {action_name}({params})")
        
    #     # 执行动作
    #     result = self._execute_action(action_name, params)
        
    #     if not result["success"]:
    #         print(f"动作执行失败: {result['message']}")
        
    #     return result
    
    def execute_all_actions(self):
        """执行队列中的所有动作
        
        返回:
            list: 所有动作的执行结果
        """
        self.is_executing = True
        self.execution_feedback = None
        
        results = []
        success = True
        
        # 逐步执行队列中的所有动作
        print("\n开始执行动作序列:")
        i = 1
        while not self.action_queue.empty():
            action_item = self.action_queue.get()
            action_name = action_item.get("action")
            params = action_item.get("params", {})
            
            print(f"\n[{i}] 执行: {action_name}({params})")
            i += 1
            
            # 执行动作
            result = self._execute_action(action_name, params)
            results.append(result)
            
            if not result["success"]:
                success = False
                print(f"动作执行失败: {result['message']}")
                break
            
            # 简单延时，防止动作执行过快
            time.sleep(0.5)
        
        # 生成执行反馈
        self.execution_feedback = self._generate_feedback(results, success)
        self.is_executing = False
        
        print(f"\n执行{'成功' if success else '失败'}: {self.execution_feedback}")
        return results
    
    def _execute_action(self, action_name, params):
        """执行单个动作
        
        参数:
            action_name: 动作名称
            params: 动作参数
            
        返回:
            dict: 包含执行结果的字典
        """
        if action_name not in self.action_mapping:
            return {
                "action": action_name,
                "success": False,
                "message": f"未知动作: {action_name}"
            }
        
        # 调用对应的执行方法
        return self.action_mapping[action_name](params)
    
    def _execute_open_gripper(self, params):
        """执行打开夹爪动作"""
        try:
            self.robot_control.open_gripper()
            return {
                "action": "open_gripper",
                "success": True,
                "message": "夹爪已打开"
            }
        except Exception as e:
            return {
                "action": "open_gripper",
                "success": False,
                "message": f"打开夹爪失败: {str(e)}"
            }
    
    def _execute_close_gripper(self, params):
        """执行关闭夹爪动作"""
        try:
            self.robot_control.close_gripper()
            return {
                "action": "close_gripper",
                "success": True,
                "message": "夹爪已关闭"
            }
        except Exception as e:
            return {
                "action": "close_gripper",
                "success": False,
                "message": f"关闭夹爪失败: {str(e)}"
            }
    
    def _execute_move_to_position(self, params):
        """执行移动到指定位置动作"""
        try:
            # 从参数中提取位置信息
            position = [params.get("x", 0), params.get("y", 0), params.get("z", 0)]
            orientation = params.get("orientation")
            
            result = self.robot_control.move_to_position(position, orientation)
            
            if result == 0:  # 成功返回0
                return {
                    "action": "move_to_position",
                    "success": True,
                    "message": f"已移动到位置 {position}"
                }
            else:
                return {
                    "action": "move_to_position",
                    "success": False,
                    "message": f"无法移动到位置 {position}"
                }
        except Exception as e:
            return {
                "action": "move_to_position",
                "success": False,
                "message": f"移动失败: {str(e)}"
            }
    
    def _execute_move_above_position(self, params):
        """执行移动到指定位置上方动作"""
        try:
            # 从参数中提取位置信息
            position = [params.get("x", 0), params.get("y", 0), params.get("z", 0)]
            height = params.get("height", 0.2)
            orientation = params.get("orientation")
            
            result = self.robot_control.move_above_position(position, height, orientation)
            
            if result == 0:  # 成功返回0
                return {
                    "action": "move_above_position",
                    "success": True,
                    "message": f"已移动到位置 {position} 上方 {height}m处"
                }
            else:
                return {
                    "action": "move_above_position",
                    "success": False,
                    "message": f"无法移动到位置 {position} 上方"
                }
        except Exception as e:
            return {
                "action": "move_above_position",
                "success": False,
                "message": f"移动失败: {str(e)}"
            }
    
    def _execute_grasp_at_position(self, params):
        """执行在指定位置抓取动作"""
        try:
            # 从参数中提取位置信息
            position = [params.get("x", 0), params.get("y", 0), params.get("z", 0)]
            orientation = params.get("orientation")
            
            result = self.robot_control.grasp_at_position(position, orientation)
            
            if result == 0:  # 成功返回0
                return {
                    "action": "grasp_at_position",
                    "success": True,
                    "message": f"已在位置 {position} 抓取物体"
                }
            else:
                return {
                    "action": "grasp_at_position",
                    "success": False,
                    "message": f"无法在位置 {position} 抓取物体"
                }
        except Exception as e:
            return {
                "action": "grasp_at_position",
                "success": False,
                "message": f"抓取失败: {str(e)}"
            }
    
    def _execute_place_at_position(self, params):
        """执行在指定位置放置动作"""
        try:
            # 从参数中提取位置信息
            position = [params.get("x", 0), params.get("y", 0), params.get("z", 0)]
            orientation = params.get("orientation")
            
            result = self.robot_control.place_at_position(position, orientation)
            
            if result == 0:  # 成功返回0
                return {
                    "action": "place_at_position",
                    "success": True,
                    "message": f"已在位置 {position} 放置物体"
                }
            else:
                return {
                    "action": "place_at_position",
                    "success": False,
                    "message": f"无法在位置 {position} 放置物体"
                }
        except Exception as e:
            return {
                "action": "place_at_position",
                "success": False,
                "message": f"放置失败: {str(e)}"
            }
    
    def _generate_feedback(self, results, overall_success):
        """生成执行反馈信息
        
        参数:
            results: 各动作执行结果
            overall_success: 整体是否成功
            
        返回:
            str: 反馈信息
        """
        if overall_success:
            return f"所有{len(results)}个动作均执行成功。"
        else:
            # 找出第一个失败的动作
            for i, result in enumerate(results):
                if not result["success"]:
                    return f"执行失败。在执行第{i+1}个动作（{result['action']}）时遇到错误：{result['message']}。"
            
            return "执行失败，但未找到具体失败原因。"
    
    def get_execution_feedback(self):
        """获取执行反馈
        
        返回:
            str: 执行反馈信息
            None: 如果尚未执行完成
        """
        return self.execution_feedback
    
    def is_busy(self):
        """检查是否正在执行动作
        
        返回:
            bool: 是否正在执行动作
        """
        return self.is_executing 