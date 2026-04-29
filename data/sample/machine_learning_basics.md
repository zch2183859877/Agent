# 机器学习基础

## 什么是机器学习？

机器学习（Machine Learning）是人工智能（AI）的一个子领域，它使计算机系统能够从数据中学习和改进，而无需进行明确的编程。

## 机器学习的类型

### 1. 监督学习（Supervised Learning）

在监督学习中，算法从标记的训练数据中学习，然后对新数据进行预测。

**常见算法：**
- 线性回归（Linear Regression）
- 逻辑回归（Logistic Regression）
- 决策树（Decision Trees）
- 随机森林（Random Forest）
- 支持向量机（SVM）
- 神经网络（Neural Networks）

**应用场景：**
- 图像分类
- 垃圾邮件检测
- 房价预测
- 医疗诊断

### 2. 无监督学习（Unsupervised Learning）

无监督学习从未标记的数据中发现隐藏的模式和结构。

**常见算法：**
- K-均值聚类（K-Means Clustering）
- 层次聚类（Hierarchical Clustering）
- 主成分分析（PCA）
- 关联规则学习

**应用场景：**
- 客户细分
- 异常检测
- 数据降维
- 推荐系统

### 3. 强化学习（Reinforcement Learning）

强化学习通过与环境的交互来学习最优行为策略。

**核心概念：**
- 智能体（Agent）
- 环境（Environment）
- 状态（State）
- 动作（Action）
- 奖励（Reward）

**应用场景：**
- 游戏AI
- 机器人控制
- 自动驾驶
- 资源调度

## 机器学习工作流程

1. **数据收集** - 获取训练数据
2. **数据预处理** - 清洗、转换、标准化
3. **特征工程** - 选择和创建特征
4. **模型选择** - 选择合适的算法
5. **模型训练** - 使用训练数据拟合模型
6. **模型评估** - 使用测试数据评估性能
7. **模型优化** - 调参、交叉验证
8. **模型部署** - 将模型应用到生产环境

## 常用评估指标

### 分类问题

- **准确率（Accuracy）** - 正确预测的比例
- **精确率（Precision）** - 预测为正例中实际为正例的比例
- **召回率（Recall）** - 实际为正例中被正确预测的比例
- **F1分数** - 精确率和召回率的调和平均

### 回归问题

- **均方误差（MSE）** - 预测值与真实值差的平方的平均
- **均方根误差（RMSE）** - MSE 的平方根
- **平均绝对误差（MAE）** - 预测值与真实值差的绝对值的平均
- **R²分数** - 模型解释的方差比例

## Python 机器学习库

### Scikit-learn

```python
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score

# 加载数据
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2)

# 训练模型
model = RandomForestClassifier()
model.fit(X_train, y_train)

# 预测
predictions = model.predict(X_test)
accuracy = accuracy_score(y_test, predictions)
```

### TensorFlow

```python
import tensorflow as tf

# 创建模型
model = tf.keras.Sequential([
    tf.keras.layers.Dense(128, activation='relu'),
    tf.keras.layers.Dense(10, activation='softmax')
])

# 编译模型
model.compile(optimizer='adam',
              loss='sparse_categorical_crossentropy',
              metrics=['accuracy'])

# 训练模型
model.fit(X_train, y_train, epochs=10)
```

### PyTorch

```python
import torch
import torch.nn as nn

# 定义模型
class Net(nn.Module):
    def __init__(self):
        super(Net, self).__init__()
        self.fc1 = nn.Linear(784, 128)
        self.fc2 = nn.Linear(128, 10)

    def forward(self, x):
        x = torch.relu(self.fc1(x))
        x = self.fc2(x)
        return x

# 创建模型实例
model = Net()
```

## 学习资源

- 《机器学习》- 周志华
- 《统计学习方法》- 李航
- Coursera 机器学习课程
- Kaggle 竞赛平台

## 总结

机器学习是一个快速发展的领域，掌握其基础知识对于理解和应用人工智能技术至关重要。通过不断学习和实践，可以更好地利用机器学习解决实际问题。
