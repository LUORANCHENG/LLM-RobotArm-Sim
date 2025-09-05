"""
大模型驱动下的具身智能机械臂抓取 - 主程序

这个文件是项目的主入口点，负责初始化和运行仿真环境。
可以通过命令行参数控制是否执行演示任务或启动大模型交互模式。
"""

from env import RobotArmEnv
import numpy as np
import argparse
import threading
import time
import queue
from llm import LLMInterface
from ActionExecutor import ActionExecutor


def demo_task(env):
    """演示机械臂抓取任务
    
    参数:
        env: 仿真环境实例
    """
    # 获取机械臂控制器
    robot_control = env.get_robot_control()
    
    # 演示抓取红色方块
    print("开始抓取红色方块...")
    red_cube_pos = [0.4, 0.3, 0.18]  # 红色方块位置
    robot_control.grasp_at_position(red_cube_pos)
    
    # 演示放置红色方块到新位置
    print("放置红色方块到新位置...")
    place_pos = [0.5, 0.3, 0.18]  # 放置位置
    robot_control.place_at_position(place_pos)
    
    # 演示抓取绿色方块
    print("开始抓取绿色方块...")
    green_cube_pos = [0.2, -0.3, 0.16]  # 绿色方块位置
    robot_control.grasp_at_position(green_cube_pos)
    
    # 演示放置绿色方块到新位置
    print("放置绿色方块到新位置...")
    place_pos = [0.3, -0.3, 0.16]  # 放置位置
    robot_control.place_at_position(place_pos)
    
    print("演示任务完成！")


def llm_interaction_thread(llm, action_executor, stop_event):
    """大模型交互线程
    
    参数:
        llm: 大模型接口实例
        action_executor: 动作执行器实例
        stop_event: 停止事件
    """
    print("\n大模型驱动的具身智能机械臂控制系统已启动")
    print("您可以输入自然语言指令控制机械臂，输入'exit'或'quit'退出")
    
    while not stop_event.is_set():
        try:
            # 获取用户输入
            instruction = input("\n请输入指令: ")
            
            # 检查是否退出
            if instruction.lower() in ["exit", "quit", "退出"]:
                print("正在退出大模型交互...")
                stop_event.set()
                break
            
            print(f"收到指令: {instruction}")
            print("正在分析指令并生成执行计划...")
            
            # 解析指令为动作序列
            action_plan = llm.parse_instruction(instruction)
            
            if not action_plan:
                print("无法解析指令为可执行的动作序列")
                continue
            
            if "plan" in action_plan:
                print(f"\n执行计划: {action_plan['plan']}")
            
            # 添加动作到执行队列
            if action_executor.add_actions(action_plan):
                print("动作已添加到执行队列")
            
            # 等待动作执行完成
            while action_executor.is_busy() and not stop_event.is_set():
                time.sleep(0.1)
            
            # 获取执行反馈
            feedback = action_executor.get_execution_feedback()
            if feedback:
                print(f"执行反馈: {feedback}")
                # 向大模型提供反馈
                llm.provide_feedback(feedback)
            
        except KeyboardInterrupt:
            print("\n接收到中断信号，正在退出大模型交互...")
            stop_event.set()
            break
        except Exception as e:
            print(f"发生错误: {str(e)}")
    
    print("大模型交互已结束")


def main():
    """主函数，创建并运行仿真环境"""
    # 解析命令行参数
    parser = argparse.ArgumentParser(description='大模型驱动下的具身智能机械臂抓取')
    parser.add_argument('--demo', action='store_true', help='运行演示任务')
    parser.add_argument('--llm', action='store_true', help='启动大模型交互模式')
    parser.add_argument('--api-key', type=str, help='DeepSeek API密钥')
    args = parser.parse_args()
    
    print("初始化具身智能机械臂抓取仿真环境...")
    # 创建仿真环境实例
    env = RobotArmEnv()
    print("环境加载完成")
    
    # 获取机械臂控制器
    robot_control = env.get_robot_control()
    
    # 创建动作执行器
    action_executor = ActionExecutor(robot_control)
    
    # 创建停止事件
    stop_event = threading.Event()
    
    # 创建大模型交互线程
    if args.llm:
        # 创建大模型接口
        print("初始化大模型接口...")
        llm = LLMInterface(api_key=args.api_key)
        
        # 创建并启动大模型交互线程
        llm_thread = threading.Thread(
            target=llm_interaction_thread,
            args=(llm, action_executor, stop_event)
        )
        llm_thread.daemon = True  # 设置为守护线程，主线程结束时自动结束
        llm_thread.start()
    
    if args.demo:
        # 运行演示任务
        demo_task(env)
    
    # # 创建执行线程
    # def execution_thread():
    #     while not stop_event.is_set():
    #         # 如果有动作需要执行且当前没有正在执行的动作
    #         if not action_executor.action_queue.empty() and not action_executor.is_busy():
    #             # 执行所有动作
    #             action_executor.execute_all_actions()
    #         time.sleep(0.1)  # 避免CPU占用过高
    
    # # 启动执行线程
    # exec_thread = threading.Thread(target=execution_thread)
    # exec_thread.daemon = True
    # exec_thread.start()
    
    print("仿真环境已创建，开始运行...")
    try:
        # 运行仿真环境主循环
        while not stop_event.is_set():
            # 如果有动作需要执行且当前没有正在执行的动作
            if not action_executor.action_queue.empty() and not action_executor.is_busy():
                # 执行所有动作
                action_executor.execute_all_actions()
            else:
                env.step()
            
            # 检查是否按下ESC键退出
            if env.viewer.window.key_down("escape"):
                print("检测到ESC键，正在退出...")
                stop_event.set()
                break
    except KeyboardInterrupt:
        print("\n接收到中断信号，正在退出...")
        stop_event.set()
    finally:
        print("仿真已结束")


if __name__ == "__main__":
    main() 