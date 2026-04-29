# Python 编程语言简介

## 概述

Python 是一种高级、通用、解释型编程语言，由 Guido van Rossum 于 1991 年首次发布。Python 的设计哲学强调代码的可读性和简洁性，使其成为初学者和专业开发者的热门选择。

## 主要特点

### 1. 简洁易读

Python 使用缩进来定义代码块，而不是使用大括号或其他符号。这使得代码更加清晰易读。

```python
def greet(name):
    if name:
        print(f"Hello, {name}!")
    else:
        print("Hello, World!")
```

### 2. 动态类型

Python 是动态类型语言，变量不需要预先声明类型。

```python
x = 10        # 整数
x = "hello"   # 字符串
x = [1, 2, 3] # 列表
```

### 3. 丰富的标准库

Python 拥有庞大的标准库，涵盖了文件处理、网络编程、数据库接口等众多领域。

### 4. 跨平台

Python 可以在 Windows、macOS、Linux 等多种操作系统上运行。

## 应用领域

1. **Web 开发** - Django、Flask 等框架
2. **数据科学** - Pandas、NumPy、Matplotlib
3. **机器学习** - TensorFlow、PyTorch、Scikit-learn
4. **自动化脚本** - 系统管理、任务自动化
5. **科学计算** - SciPy、SymPy
6. **游戏开发** - Pygame

## 学习资源

- 官方文档: https://docs.python.org
- Python 教程: https://docs.python.org/3/tutorial
- PyPI 包索引: https://pypi.org

## 版本信息

- Python 2.x - 已停止维护
- Python 3.x - 当前主流版本（推荐使用）

## 代码示例

### 列表推导式

```python
squares = [x**2 for x in range(10)]
# [0, 1, 4, 9, 16, 25, 36, 49, 64, 81]
```

### 字典操作

```python
person = {"name": "Alice", "age": 30}
print(person.get("name", "Unknown"))
```

### 文件处理

```python
with open("file.txt", "r") as f:
    content = f.read()
```

### 异常处理

```python
try:
    result = 10 / 0
except ZeroDivisionError:
    print("不能除以零")
finally:
    print("执行完成")
```

## 总结

Python 是一门功能强大且易于学习的编程语言，适用于各种开发场景。无论是初学者还是经验丰富的开发者，Python 都是一个优秀的选择。
