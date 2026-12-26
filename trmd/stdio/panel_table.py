# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:panel_table.py
from typing import List

import pyrogram

from rich.table import Table
from rich.style import Style

from trmd import console


class PanelTable:
    def __init__(self, title: str, header: tuple, data: list, styles: dict = None, show_lines: bool = False):
        self.title: str = title
        self.header: tuple = header
        self.data: list = data
        self.table = Table(title=title, highlight=True, show_lines=show_lines)
        self.table.title_style = Style(color='white', bold=True)
        # 添加列。
        for __, col in enumerate(header):
            style = styles.get(col, {}) if styles else {}
            self.table.add_column(col, **style)

        # 添加数据行。
        for row in data:
            self.table.add_row(*map(str, row))  # 确保数据项是字符串类型，防止类型错误。

    def print_meta(self):
        console.print(self.table, justify='center')

    def to_rich_table(self) -> pyrogram.types.InputRichBlockTable:
        """将表格转换为富文本表格块,供InputRichMessage的blocks使用。"""
        cells = [[
            pyrogram.types.RichBlockTableCell(text=str(header_cell), is_header=True)
            for header_cell in self.header
        ]]
        cells.extend([
            [pyrogram.types.RichBlockTableCell(text=str(cell)) for cell in row]
            for row in self.data
        ])
        return pyrogram.types.InputRichBlockTable(
            cells=cells,
            caption=self.title,
            is_bordered=True,
            is_striped=True
        )

    def to_markdown(self) -> str:
        """将表格转换为 GitHub 风格的 Markdown 表格字符串(不分片)。"""
        return '\n'.join(self.to_markdown_chunks(max_len=1 << 30))

    def to_markdown_chunks(self, max_len: int = 30000) -> List[str]:
        """将表格转换为若干 GitHub 风格 Markdown 表格字符串。

        每个分片长度不超过 ``max_len``,且各自带有表头,以便单独发送时仍可阅读。
        用于规避 Telegram 富文本消息的长度上限(约 32768 字符)。
        """

        def _cell(value) -> str:
            text: str = str(value)
            # 去除换行,避免破坏 Markdown 表格结构,并转义管道符。
            text = text.replace('\n', ' ').replace('\r', ' ').replace('|', '\\|')
            return text

        header_cells: list = [_cell(h) for h in self.header]
        header_line: str = '| ' + ' | '.join(header_cells) + ' |'
        sep_line: str = '| ' + ' | '.join(['---'] * len(header_cells)) + ' |'
        title_lines: list = [f'## {self.title}', ''] if self.title else []

        # 每个分片都要额外承载:标题 + 表头 + 分隔行,预留这部分开销。
        overhead: int = len('\n'.join(title_lines + [header_line, sep_line])) + 2
        budget: int = max(max_len - overhead, 200)  # 至少保证能放入一行数据。

        chunks: List[str] = []
        current_rows: List[str] = []
        current_len: int = 0

        def _flush() -> None:
            nonlocal current_rows, current_len
            if current_rows:
                parts: list = title_lines + [header_line, sep_line] + current_rows
                chunks.append('\n'.join(parts))
                current_rows = []
                current_len = 0

        for row in self.data:
            row_line: str = '| ' + ' | '.join(_cell(c) for c in row) + ' |'
            row_len: int = len(row_line) + 1  # +1 代表行尾换行符。
            # 已有数据且追加本行会超预算,则先将已有行成片。
            if current_rows and current_len + row_len > budget:
                _flush()
            current_rows.append(row_line)
            current_len += row_len
            # 本片已达预算(含单行超限的情况),立即成片,避免后续行挤爆。
            if current_len >= budget:
                _flush()
        _flush()
        return chunks
