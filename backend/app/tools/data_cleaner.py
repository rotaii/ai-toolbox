"""Data cleaning tool."""
import pandas as pd
import io
from dataclasses import dataclass
from app.services.llm_service import LLMService, LLMResponse
from app.services.prompt_loader import load_template


@dataclass
class ColumnInfo:
    name: str
    dtype: str
    null_count: int
    null_pct: float
    sample_values: list


def analyze_dataframe(df: pd.DataFrame) -> tuple[list[ColumnInfo], list[str]]:
    columns = []
    issues = []
    for col in df.columns:
        null_count = int(df[col].isnull().sum())
        null_pct = round(null_count / len(df) * 100, 1)
        samples = [str(s)[:50] for s in df[col].dropna().head(3).tolist()]
        columns.append(ColumnInfo(name=str(col), dtype=str(df[col].dtype), null_count=null_count, null_pct=null_pct, sample_values=samples))
        if null_pct > 30:
            issues.append(f"列 `{col}` 缺失率高达 {null_pct}%")
        elif null_pct > 0:
            issues.append(f"列 `{col}` 有 {null_count} 个缺失值 ({null_pct}%)")
    dup_count = int(df.duplicated().sum())
    if dup_count > 0:
        issues.append(f"发现 {dup_count} 行完全重复的数据")
    for col in df.select_dtypes(include=["object"]).columns:
        try:
            pd.to_numeric(df[col].dropna(), errors="raise")
            issues.append(f"列 `{col}` 看起来是数值型但被识别为文本，建议转换")
        except (ValueError, TypeError):
            pass
    return columns, issues


async def process_data_cleaning(file_content: bytes, filename: str, model: str = None) -> tuple[LLMResponse, pd.DataFrame]:
    try:
        df = pd.read_csv(io.BytesIO(file_content))
    except Exception as e:
        raise ValueError(f"CSV解析失败: {e}")
    if len(df) == 0:
        raise ValueError("CSV文件为空")
    columns, issues = analyze_dataframe(df)
    if not issues:
        issues = ["数据质量良好，未发现明显问题"]
    prompt = load_template("data_clean", filename=filename, row_count=len(df), col_count=len(df.columns), columns=columns, issues=issues)
    llm_response = await LLMService.call(
        prompt=prompt,
        system="你是一个资深的数据清洗专家，精通pandas和数据质量管理。请生成可直接执行的Python代码。",
        model=model,
    )
    return llm_response, df
