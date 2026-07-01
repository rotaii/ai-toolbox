你是一个数据分析和清洗专家。请分析以下数据集信息并生成Python清洗代码。

## 数据集概况

- **文件名**：{{ filename }}
- **总行数**：{{ row_count }}
- **总列数**：{{ col_count }}
- **列信息**：
{% for col in columns %}
  - `{{ col.name }}` ({{ col.dtype }})：缺失值 {{ col.null_count }} ({{ col.null_pct }}%){% if col.sample_values %}，示例值：{{ col.sample_values | join(", ") }}{% endif %}
{% endfor %}

## 已检测到的问题
{% for issue in issues %}
- ⚠️ {{ issue }}
{% endfor %}

---

## 请输出以下内容

### 1. 问题诊断
列出你发现的所有数据质量问题（格式不一致、异常值、重复行等）

### 2. 清洗代码
生成完整的 Python (pandas) 代码，要求：
- 代码可直接执行
- 每一步清洗操作前加注释说明
- 保留原始数据的副本
- 输出清洗前后的对比统计

```python
import pandas as pd
# 你的清洗代码...
```

### 3. 清洗建议
说明哪些操作是自动执行的，哪些建议人工确认
