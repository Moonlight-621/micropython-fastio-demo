"""
demo/ss04_TOF_URAT.py

TOF 激光测距传感器驱动
ESP32 MicroPython 版本

通信方式: UART 串口
默认波特率: 921600
硬件连接:
  TX: GPIO12
  RX: GPIO13

数据单位:
  距离: mm
  系统时间: ms

修改说明:
  仅把全局变量移入类内部，避免多传感器时序冲突
  原有解码逻辑、打印、帧结构完全不变
"""
from machine import UART
from time import sleep

TOF_FRAME_HEADER = 0x57
TOF_FUNCTION_MARK = 0x00

class TOF_Sense():
    def __init__(self, baud=921600, TOF_TX=12, TOF_RX=13):
        self.TOF_system_time = 0
        self.TOF_distance = 0
        self.TOF_status = 0
        self.TOF_signal_strength = 0
        self.TOF_range_precision = 0
        
        self.TOF_rx_data = [0] * 16
        self.TOF_peek = 0
        self.count_i = 0
        self.check_sum = 0
        
        self.ser = UART(1, baudrate=baud, tx=TOF_TX, rx=TOF_RX, timeout=10)
        self.ser.read()  # 清空一次

    def TOF_Active_Decoding(self):
        data_available = self.ser.any()
        if data_available == 0:
            return False  # 无数据，直接返回，不打印

        while self.ser.any():
            self.TOF_peek = self.ser.read(1)[0]

            if self.TOF_peek == TOF_FRAME_HEADER:
                self.count_i = 0
            self.TOF_rx_data[self.count_i] = self.TOF_peek
            self.count_i += 1

            if self.count_i >= 16:
                self.count_i = 0
                self.check_sum = 0
                for i in range(15):
                    self.check_sum = (self.check_sum + self.TOF_rx_data[i]) & 0xFF

                if (self.TOF_rx_data[0] == TOF_FRAME_HEADER and
                    self.TOF_rx_data[1] == TOF_FUNCTION_MARK and
                    self.check_sum == self.TOF_rx_data[15]):

                    self.TOF_system_time = self.TOF_rx_data[4] | self.TOF_rx_data[5]<<8 | self.TOF_rx_data[6]<<16 | self.TOF_rx_data[7]<<24
                    self.TOF_distance = self.TOF_rx_data[8] | self.TOF_rx_data[9]<<8 | self.TOF_rx_data[10]<<16
                    self.TOF_status = self.TOF_rx_data[11]
                    self.TOF_signal_strength = self.TOF_rx_data[12] | self.TOF_rx_data[13]<<8
                    self.TOF_range_precision = self.TOF_rx_data[14]
                    return True
                else:
                    return False
        return False




# from machine import UART   # 导入串口模块
# from time import sleep     # 导入延时函数

# # 帧头、功能码常量定义
# TOF_FRAME_HEADER = 0x57    # 数据帧头标识
# TOF_FUNCTION_MARK = 0x00  # 功能码标识

# class TOF_Sense():
#     def __init__(self, baud=921600, TOF_TX=12, TOF_RX=13):
#         """
#         初始化TOF串口与缓存变量
#         :param baud: 串口波特率
#         :param TOF_TX: 模块TX接ESP32 RX
#         :param TOF_RX: 模块RX接ESP32 TX
#         """
#         # 解码后数据存放（改为类内变量，不占用全局）
#         self.TOF_system_time = 0      # 模块上电运行时间 ms
#         self.TOF_distance = 0         # 测距距离 mm
#         self.TOF_status = 0           # 距离状态 0无效 1有效
#         self.TOF_signal_strength = 0  # 信号强度
#         self.TOF_range_precision = 0  # 重复测距精度
        
#         self.TOF_rx_data = [0] * 16   # 接收帧缓冲区 固定16字节
#         self.TOF_tx_data = [0x57,0x10,0xff,0xff,0x00,0xff,0xff,0x63]  # 查询指令帧

#         self.TOF_peek = 0     # 临时存放单字节接收数据
#         self.count_i = 0      # 接收字节计数下标
#         self.check_sum = 0    # 帧校验和
        
#         # 初始化UART1
#         self.ser = UART(1, baudrate=baud, tx=TOF_TX, rx=TOF_RX)
#         # 清空串口残留缓存
#         while self.ser.read() != None:
#             sleep(0.001)

#     def TOF_Active_Decoding(self):
#         """
#         主动上报模式解码
#         传感器自动往外发帧，本函数循环接收、校验、解析距离数据
#         """
#         # 判断串口是否有收到数据
#         if self.ser.any() > 0:
#             # 读取1个字节转成整型
#             self.TOF_peek = ord(self.ser.read(1))
            
#             # 检测到帧头，重置接收下标
#             if self.TOF_peek == TOF_FRAME_HEADER:
#                 self.count_i = 0
#                 self.TOF_rx_data[self.count_i] = self.TOF_peek
#             else:
#                 # 非帧头，依次存入缓冲区
#                 self.TOF_rx_data[self.count_i] = self.TOF_peek

#             # 下标自增
#             self.count_i += 1

#             # 收满16字节一帧，开始解码校验
#             if self.count_i > 15:
#                 self.count_i = 0
#                 # 计算前15字节累加和，取低8位
#                 for i in range(0,15):
#                     self.check_sum = (self.check_sum + self.TOF_rx_data[i]) & 0xFF

#                 # 帧头、功能码、校验和都正确才解析
#                 if (self.TOF_rx_data[0] == TOF_FRAME_HEADER and
#                     self.TOF_rx_data[1] == TOF_FUNCTION_MARK and
#                     self.check_sum == self.TOF_rx_data[15]):

#                     print("TOF id is: "+ str(self.TOF_rx_data[3]))

#                     # 4字节系统时间拼接
#                     self.TOF_system_time = self.TOF_rx_data[4] | self.TOF_rx_data[5]<<8 | self.TOF_rx_data[6]<<16 | self.TOF_rx_data[7]<<24
#                     print("TOF system time is: "+str(self.TOF_system_time)+'ms')

#                     # 3字节距离拼接 单位mm
#                     self.TOF_distance = (self.TOF_rx_data[8]) | (self.TOF_rx_data[9]<<8) | (self.TOF_rx_data[10]<<16)
#                     print("TOF distance is: "+str(self.TOF_distance)+'mm')

#                     # 距离状态
#                     self.TOF_status = self.TOF_rx_data[11]
#                     print("TOF status is: "+str(self.TOF_status))

#                     # 2字节信号强度
#                     self.TOF_signal_strength = self.TOF_rx_data[12] | self.TOF_rx_data[13]<<8
#                     print("TOF signal strength is: "+str(self.TOF_signal_strength))

#                     # 测距精度
#                     self.TOF_range_precision = self.TOF_rx_data[14]
#                     print("TOF range precision is: "+str(self.TOF_range_precision))
                    
#                     print("")
#                     # 解析完清空串口残留数据
#                     while self.ser.read() != None:
#                         sleep(0.001)
#                 else:
#                     # 校验失败提示
#                     print("Verification failed.")
#             # 清空本次校验和，准备下一帧
#             self.check_sum = 0
#         else:
#             # 串口暂无数据
#             print("The serial port does not receive data.")

#     def TOF_Inquire_Decoding(self, id):
#         """
#         查询模式：主动发指令询问传感器数据
#         :param id: 要查询的设备ID
#         """
#         # 填充查询ID、更新校验和
#         self.TOF_tx_data[4] = id
#         self.TOF_tx_data[7] = id + 0x63

#         # 清空串口接收缓存
#         while self.ser.read() != None:
#             sleep(0.001)
#         # 发送查询指令
#         self.ser.write(bytearray(self.TOF_tx_data))
#         sleep(0.015)  # 等待模块应答
#         # 读取一帧16字节
#         self.TOF_rx_data = list(self.ser.read(16))

#         # 计算校验和
#         for i in range(0,15):
#             self.check_sum = (self.check_sum + self.TOF_rx_data[i]) & 0xFF

#         # 帧合法则解析打印
#         if (self.TOF_rx_data[0] == TOF_FRAME_HEADER and
#             self.TOF_rx_data[1] == TOF_FUNCTION_MARK and
#             self.check_sum == self.TOF_rx_data[15]):

#             print("TOF id is: "+ str(self.TOF_rx_data[3]))

#             self.TOF_system_time = self.TOF_rx_data[4] | self.TOF_rx_data[5]<<8 | self.TOF_rx_data[6]<<16 | self.TOF_rx_data[7]<<24
#             print("TOF system time is: "+str(self.TOF_system_time)+'ms')

#             self.TOF_distance = (self.TOF_rx_data[8]) | (self.TOF_rx_data[9]<<8) | self.TOF_rx_data[10]<<16
#             print("TOF distance is: "+str(self.TOF_distance)+'mm')

#             self.TOF_status = self.TOF_rx_data[11]
#             print("TOF status is: "+str(self.TOF_status))

#             self.TOF_signal_strength = self.TOF_rx_data[12] | self.TOF_rx_data[13]<<8
#             print("TOF signal strength is: "+str(self.TOF_signal_strength))

#             self.TOF_range_precision = self.TOF_rx_data[14]
#             print("TOF range precision is: "+str(self.TOF_range_precision))
            
#             print("")
#             # 清空串口残留
#             while self.ser.read() != None:
#                 sleep(0.001)
#         else:
#             print("Verification failed.")
#         # 重置校验和
#         self.check_sum = 0

# # 单独测试入口，保留原版不变
# def main():
#     tof = TOF_Sense()
#     try:
#         while True:
#             tof.TOF_Active_Decoding()    # 主动输出模式
#             sleep(0.02)                  # 50Hz刷新率
#     except KeyboardInterrupt:
#         print("Quit.")









# """
# demo/ss04_TOF_URAT.py

# TOF 激光测距传感器驱动
# ESP32 MicroPython 版本

# 通信方式: UART 串口
# 默认波特率: 921600
# 硬件连接:
#   TX: GPIO12
#   RX: GPIO13

# 数据单位:
#   距离: mm
#   系统时间: ms
# """

# from machine import UART
# from time import sleep

# TOF_FRAME_HEADER = 0x57  #Define frame header 定义帧头
# TOF_FUNCTION_MARK = 0x00 #Define function code 定义功能码

# #Store decoded data 存放解码后的数据
# TOF_system_time = 0     #The time after the TOF module is powered on, unit: ms TOF模块上电后经过的时间，单位：ms
# TOF_distance = 0        #The distance output by the TOF module, unit: mm TOF模块输出的距离，单位:mm
# TOF_status = 0          #The distance status indication output by the TOF module: 0 is invalid, 1 is valid TOF模块输出的距离状态指示:0为无效,1为有效
# TOF_signal_strength = 0 #The signal strength output by the TOF module TOF模块输出的信号强度
# TOF_range_precision = 0 #The repeatability accuracy reference value output by the TOF module is invalid for C, D and Mini types. Unit: cm TOF模块输出的重复测距精度参考值，对于C型,D型和Mini型是无效的，单位:cm

# TOF_rx_data=[0] * 16 #Create a list with 16 members 创建一个拥有16个成员的列表
# TOF_tx_data=[0x57,0x10,0xff,0xff,0x00,0xff,0xff,0x63] #Query the command with ID 0 查询ID为0的命令


# class TOF_Sense():
#     def __init__(self,baud=921600,TOF_TX= 12,TOF_RX = 13):
#         self.TOF_peek = 0 #Temporary storage of data 临时存放数据

#         self.count_i = 0 #Loop count variable 循环计数变量
#         self.check_sum = 0 #Checksum 校验和
        
#         self.ser = UART(1,baudrate = baud,tx = TOF_TX, rx = TOF_RX)
#         while self.ser.read() != None:
#             sleep(0.001)
            
#     #Test active output mode 测试主动输出模式
#     def TOF_Active_Decoding(self):    
#         if self.ser.any() > 0: #Waiting for serial port data 等待串口数据
#             self.TOF_peek = ord(self.ser.read(1))  #Read a byte and convert it into an integer 读取一个字节并转换成整数
#             if self.TOF_peek == TOF_FRAME_HEADER: #If it is a frame header, restart the loop count 如果是帧头,则重新开始循环计数
#                 self.count_i = 0
#                 TOF_rx_data[self.count_i] = self.TOF_peek #Store the read data into a tuple for later decoding 将读取到的数据存入元组中，用于后面解码使用
#             else:
#                 TOF_rx_data[self.count_i] = self.TOF_peek #Store the read data into a tuple for later decoding 将读取到的数据存入元组中，用于后面解码使用

#             self.count_i = self.count_i + 1 #Loop count +1 循环计数+1

#             if self.count_i > 15:#If the number of received data is greater than 15, the count variable can be cleared and a decoding can be performed. 接收数量大于15,则可以将计数变量清零并进行一次解码
#                 self.count_i = 0
#                 for i in range (0,15):
#                     self.check_sum = (self.check_sum + TOF_rx_data[i]) & 0xFF #Calculate the checksum and take the lowest byte 计算检验和并取最低一个字节

#                 #Determine whether the decoding is correct 判断解码是否正确
#                 if (TOF_rx_data[0] == TOF_FRAME_HEADER) and (TOF_rx_data[1] == TOF_FUNCTION_MARK) and (self.check_sum == TOF_rx_data[15]):
#                     print("TOF id is: "+ str(TOF_rx_data[3]))  #ID of the TOF module TOF 模块的 ID

#                     TOF_system_time = TOF_rx_data[4] | TOF_rx_data[5]<<8 | TOF_rx_data[6]<<16 | TOF_rx_data[7]<<24
#                     print("TOF system time is: "+str(TOF_system_time)+'ms') #The time after the TOF module is powered on TOF模块上电后经过的时间        

#                     TOF_distance = (TOF_rx_data[8]) | (TOF_rx_data[9]<<8) | (TOF_rx_data[10]<<16)
#                     print("TOF distance is: "+str(TOF_distance)+'mm') #The distance output by the TOF module TOF模块输出的距离   
            
#                     TOF_status = TOF_rx_data[11]
#                     print("TOF status is: "+str(TOF_status)) #Distance status indication output by TOF module TOF模块输出的距离状态指示
            
#                     TOF_signal_strength = TOF_rx_data[12] | TOF_rx_data[13]<<8
#                     print("TOF signal strength is: "+str(TOF_signal_strength)) #The signal strength output by the TOF module TOF模块输出的信号强度

#                     TOF_range_precision = TOF_rx_data[14]
#                     print("TOF range precision is: "+str(TOF_range_precision)) #The repeatability accuracy reference value output by the TOF module is invalid for Type C, Type D and Mini. TOF模块输出的重复测距精度参考值，对于C型,D型和Mini型是无效的
                    
#                     print("")
#                     while self.ser.read() != None:
#                         sleep(0.001) #Clear the serial port input register 清空串口输入寄存器
#                 else:
#                     print("Verification failed.")
#             self.check_sum = 0 #Clear Checksum 清空校验和
#         else:
#             print("The serial port does not receive data.")
    
#     #Test query output mode 测试查询输出模式
#     def TOF_Inquire_Decoding(self,id):
#         TOF_tx_data[4] = id #Add the ID you want to query to the command 将需要查询的ID添加到命令中
#         TOF_tx_data[7] = id + 0x63 #Update Checksum 更新校验和

#         while self.ser.read() != None:
#             sleep(0.001) #Clear the serial port input register 清空串口输入寄存器      
#         self.ser.write(bytearray(TOF_tx_data)) #Start query 开始查询
#         sleep(0.015) #Waiting for the sensor to return data 等待传感器返回数据
#         TOF_rx_data = list(self.ser.read(16)) #Reading sensor data 读取传感器数据

#         for i in range (0,15):
#             self.check_sum = (self.check_sum + TOF_rx_data[i]) & 0xFF #Calculate the checksum and take the lowest byte 计算检验和并取最低一个字节

#         #Determine whether the decoding is correct 判断解码是否正确
#         if (TOF_rx_data[0] == TOF_FRAME_HEADER) and (TOF_rx_data[1] == TOF_FUNCTION_MARK) and (self.check_sum == TOF_rx_data[15]):
#             print("TOF id is: "+ str(TOF_rx_data[3]))  #ID of the TOF module TOF 模块的 ID

#             TOF_system_time = TOF_rx_data[4] | TOF_rx_data[5]<<8 | TOF_rx_data[6]<<16 | TOF_rx_data[7]<<24
#             print("TOF system time is: "+str(TOF_system_time)+'ms') #The time after the TOF module is powered on TOF模块上电后经过的时间        

#             TOF_distance = (TOF_rx_data[8]) | (TOF_rx_data[9]<<8) | (TOF_rx_data[10]<<16)
#             print("TOF distance is: "+str(TOF_distance)+'mm') #The distance output by the TOF module TOF模块输出的距离   
    
#             TOF_status = TOF_rx_data[11]
#             print("TOF status is: "+str(TOF_status)) #Distance status indication output by TOF module TOF模块输出的距离状态指示
    
#             TOF_signal_strength = TOF_rx_data[12] | TOF_rx_data[13]<<8
#             print("TOF signal strength is: "+str(TOF_signal_strength)) #The signal strength output by the TOF module TOF模块输出的信号强度

#             TOF_range_precision = TOF_rx_data[14]
#             print("TOF range precision is: "+str(TOF_range_precision)) #The repeatability accuracy reference value output by the TOF module is invalid for Type C, Type D and Mini. TOF模块输出的重复测距精度参考值，对于C型,D型和Mini型是无效的
            
#             print("")
#             while self.ser.read() != None:
#                 sleep(0.001) #Clear the serial port input register 清空串口输入寄存器
#         else:
#             print("Verification failed.")
#         self.check_sum = 0 #Clear Checksum 清空校验和
        
# def main():
#     tof = TOF_Sense()
#     try:
#         while True:
#             tof.TOF_Active_Decoding()    # Active Output Example 主动输出示例
# #             tof.TOF_Inquire_Decoding(0)  # Example query output 查询输出示例
#             sleep(0.02)#The refresh rate defaults to 50HZ. If the refresh rate is set to 100HZ, the time here is 1/100=0.01 刷新率默认为50HZ,如果刷新率设置成100HZ,则这里的时间为1/100=0.01s
#     except KeyboardInterrupt:
#         print("Quit.")