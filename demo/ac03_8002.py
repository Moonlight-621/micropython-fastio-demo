"""
demo/ac03_8002.py

有源/无源蜂鸣器 PWM 音乐播放
支持 简谱播放
GPIO 可自由指定
"""
from machine import Pin, PWM
from time import sleep

# 音调频率定义
D0 = 0
D1 = 262
D2 = 293
D3 = 329
D4 = 349
D5 = 392
D6 = 440
D7 = 494
M1 = 523
M2 = 586
M3 = 658
M4 = 697
M5 = 783
M6 = 879
M7 = 987
H1 = 1045
H2 = 1171
H3 = 1316
H4 = 1393
H5 = 1563
H6 = 1755
H7 = 1971

# 乐谱
tune = [
    M3, M3, M4, M5,
    M5, M4, M3, M2,
    M1, M1, M2, M3,
    M3, M2, M2,
    M3, M3, M4, M5,
    M5, M4, M3, M2,
    M1, M1, M2, M3,
    M2, M1, M1,
    M2, M2, M3, M1,
    M2, M3, M4, M3, M1,
    M2, M3, M4, M3, M2,
    M1, M2, D5, D0,
    M3, M3, M4, M5,
    M5, M4, M3, M4, M2,
    M1, M1, M2, M3,
    M2, M1, M1
]

durt = [
    1, 1, 1, 1,
    1, 1, 1, 1,
    1, 1, 1, 1,
    1.5, 0.5, 2,
    1, 1, 1, 1,
    1, 1, 1, 1,
    1, 1, 1, 1,
    1.5, 0.5, 2,
    1, 1, 1, 1,
    1, 0.5, 0.5, 1, 1,
    1, 0.5, 0.5, 1, 1,
    1, 1, 1, 1,
    1, 1, 1, 1,
    1, 1, 1, 0.5, 0.5,
    1, 1, 1, 1,
    1.5, 0.5, 2,
]

class Buzzer:
    def __init__(self, gpio=22):
        """初始化蜂鸣器，可指定GPIO"""
        self.pwm = PWM(Pin(gpio), freq=1000, duty=0)

    def play_song(self):
        """播放完整音乐"""
        print("播放音乐...")
        length = len(tune)
        for i in range(length):
            freq = tune[i]
            duration = durt[i]
            
            if freq == 0:
                self.pwm.duty(0)
            else:
                self.pwm.freq(freq)
                self.pwm.duty(20)
            
            sleep(duration * 0.5)
            self.pwm.duty(0)
            sleep(0.02)
        print("播放完成")

    def stop(self):
        """停止播放"""
        self.pwm.duty(0)

# 测试函数
def main():
    buzzer = Buzzer(gpio=22)
    buzzer.play_song()

if __name__ == "__main__":
    main()
