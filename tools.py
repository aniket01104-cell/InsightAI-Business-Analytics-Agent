# =====================================================
# InsightAI - Analytical Tools
# =====================================================
"""Dataset-specific analytical tools with compact results."""
import pandas as pd
from langchain.tools import tool


def missing_counts(df: pd.DataFrame):
    """Count null and whitespace-only cells without changing the dataset."""
    counts = df.isna().sum()
    for col in df.columns:
        s = df[col]
        if not pd.api.types.is_numeric_dtype(s):
            counts[col] += int(s.map(lambda v: isinstance(v, str) and not v.strip()).sum())
    return counts


def create_tools(df: pd.DataFrame):
    """Create analytical tools isolated to the current user dataset."""
    def compact(obj, rows=15, cols=12):
        """Bound displayed results, not the underlying calculations."""
        if isinstance(obj, pd.Series):
            obj = obj.to_frame()
        part = obj.iloc[:rows, :cols].copy()
        for c in part.columns:
            part[c] = part[c].map(lambda v: v[:100] + '…' if isinstance(v, str) and len(v)>100 else v)
        text = part.to_string(max_colwidth=100)
        return f'Showing {part.shape[0]} of {obj.shape[0]} rows; {part.shape[1]} of {obj.shape[1]} columns.\n' + (text if len(text)<=1600 else text[:1600]+'\n[Output truncated]')

    def series(column):
        """Select a column and treat whitespace-only cells as missing for analysis."""
        return df[column].map(lambda v: None if isinstance(v, str) and not v.strip() else v)

    def numeric(s):
        cleaned = s.map(lambda v: None if isinstance(v,str) and not v.strip() else v)
        converted = pd.to_numeric(cleaned, errors='coerce')
        if converted.notna().sum() != cleaned.notna().sum():
            raise ValueError('Column contains non-numeric values.')
        return converted

    def aggregation(s, operation):
        op = operation.lower()
        if op not in ('sum','mean','median','min','max','count','std','nunique'):
            raise ValueError('Unsupported aggregation')
        if op in ('sum','mean','median','std'):
            s = numeric(s)
        return s, op

    # -------------------------------------------------
    # Tool 1: Dataset Information
    # -------------------------------------------------

    @tool
    def get_data_info() -> str:
        """Get dataset dimensions and column names/types."""
        return f'Rows: {len(df)}; columns: {len(df.columns)}\n' + compact(df.dtypes.astype(str), rows=100)

    # -------------------------------------------------
    # Tool 2: Data Quality Assessment
    # -------------------------------------------------

    @tool
    def check_data_quality() -> str:
        """Count null and whitespace-only cells and exact duplicate rows."""
        m = missing_counts(df)
        return f'Missing cells (null or blank): {m.sum()}; duplicate rows: {df.duplicated().sum()}\n' + compact(m[m>0].rename('missing'), rows=40)

    # -------------------------------------------------
    # Tool 3: Descriptive Statistics
    # -------------------------------------------------

    @tool
    def get_summary_statistics(column: str = '') -> str:
        """Describe one column or a limited overview of all columns."""
        data = series(column).to_frame() if column else df.apply(lambda col: col.map(lambda v: None if isinstance(v,str) and not v.strip() else v))
        return compact(data.describe(include='all').T, rows=12)

    # -------------------------------------------------
    # Tool 4: Filter Data
    # -------------------------------------------------

    @tool
    def filter_data(column: str, operator: str, value: str) -> str:
        """Count matching rows and preview them. Operators: ==, !=, >, <, >=, <=, contains."""
        s = series(column)
        if operator == 'contains':
            mask = s.astype('string').str.contains(value, case=False, regex=False, na=False)
        else:
            if pd.api.types.is_numeric_dtype(s) or operator in ('>','<','>=','<='):
                s, value = numeric(s), float(value)
            ops = {'==':s.eq,'!=':s.ne,'>':s.gt,'<':s.lt,'>=':s.ge,'<=':s.le}
            mask = ops[operator](value) & s.notna()
        result = df[mask.fillna(False)]
        return f'Matching rows: {len(result)}\n'+compact(result, rows=5, cols=8)

    # -------------------------------------------------
    # Tool 5: Aggregate Data
    # -------------------------------------------------

    @tool
    def aggregate_data(column: str, operation: str) -> str:
        """Aggregate a column: sum, mean, median, min, max, count, std, nunique. Count excludes nulls."""
        s, op = aggregation(series(column), operation)
        return f'{op} of {column}: {s.agg(op)}'

    # -------------------------------------------------
    # Tool 6: Group-by Analysis
    # -------------------------------------------------

    @tool
    def group_by_analysis(group_column: str, value_column: str, operation: str) -> str:
        """Group by one column and aggregate another: sum, mean, median, min, max, count, std, nunique."""
        s, op = aggregation(series(value_column), operation)
        result = s.groupby(series(group_column), dropna=False, observed=True).agg(op).sort_values(ascending=False)
        return compact(result.rename(op), rows=20)

    # -------------------------------------------------
    # Tool 7: Sort Data
    # -------------------------------------------------

    @tool
    def sort_data(column: str, ascending: bool = False, limit: int = 10) -> str:
        """Rank records by a column. Ascending for lowest; descending for highest."""
        result = df.sort_values(column, ascending=ascending).head(max(1,min(limit,20)))
        return compact(result[[column]+[c for c in df.columns if c!=column]], rows=20, cols=8)

    # -------------------------------------------------
    # Tool 8: Correlation Analysis
    # -------------------------------------------------

    @tool
    def correlation_analysis() -> str:
        """Pearson correlation of numeric columns; reports strongest absolute pairs."""
        n = df.select_dtypes(include='number')
        if n.shape[1]<2: return 'At least two numeric columns required.'
        corr = n.corr()
        pairs = [(a,b,corr.loc[a,b]) for i,a in enumerate(corr.columns) for b in corr.columns[i+1:] if pd.notna(corr.loc[a,b])]
        pairs.sort(key=lambda p: abs(p[2]), reverse=True)
        return compact(pd.DataFrame(pairs,columns=['Column A','Column B','Correlation']).round(4),rows=20)

    # -------------------------------------------------
    # Tool 9: Category Frequency Analysis
    # -------------------------------------------------

    @tool
    def value_counts(column: str) -> str:
        """Count categories and their percentage of all rows, including nulls."""
        counts = series(column).value_counts(dropna=False)
        return compact(pd.DataFrame({'count':counts,'percent':(counts/len(df)*100).round(4)}),rows=25)

    # -------------------------------------------------
    # Tool 10: Cross-tabulation and Group Rates
    # -------------------------------------------------

    @tool
    def crosstab_analysis(group_column: str, category_column: str, target_value: str = '') -> str:
        """Compare categories within groups. Give target_value for exact event count and within-group rate (e.g. Yes); otherwise show counts and row percentages."""
        g = series(group_column)
        c = series(category_column)
        if target_value:
            event = c.astype('string').eq(target_value).fillna(False)
            if not event.any(): return 'Target value not found; inspect value_counts for exact categories.'
            totals = g.groupby(g,dropna=False,observed=True).size()
            hits = event.groupby(g,dropna=False,observed=True).sum()
            result = pd.DataFrame({'total':totals,'event_count':hits,'rate_percent':(hits/totals*100).round(4)}).sort_values('rate_percent',ascending=False)
            return 'Rate denominator: all rows in each group, including missing outcomes.\n'+compact(result,rows=25)
        counts = pd.crosstab(g,c)
        rates = counts.div(counts.sum(axis=1),axis=0).mul(100).round(4)
        return 'Null categories excluded. Counts:\n'+compact(counts,rows=10,cols=8)+'\nRow percentages:\n'+compact(rates,rows=10,cols=8)

    # -------------------------------------------------
    # Return all analytical tools
    # -------------------------------------------------
    return [get_data_info,check_data_quality,get_summary_statistics,filter_data,aggregate_data,group_by_analysis,sort_data,correlation_analysis,value_counts,crosstab_analysis]
