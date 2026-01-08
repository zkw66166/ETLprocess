import sys
import io

# 强制UTF-8输出
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# 测试中文输出
print("✅ 测试中文：加计扣除政策有哪些")
print(f"系统默认编码：{sys.getdefaultencoding()}")
print(f"控制台输出编码：{sys.stdout.encoding}")
