import csv
import io
from collections.abc import Iterable, Iterator
from typing import Any

CSV_HEADER: tuple[str, ...] = ("id", "title", "description", "status", "created_by", "created_at", "updated_at")


def format_csv_line(values: Iterable[object]) -> str:
  buffer = io.StringIO()
  csv.writer(buffer, lineterminator="\r\n").writerow(["" if v is None else v for v in values])
  return buffer.getvalue()


def task_to_values(task: Any) -> tuple[object, ...]:
  status = getattr(task.status, "value", task.status)
  return (
    task.id,
    task.title,
    task.description,
    status,
    task.created_by,
    task.created_at.isoformat(),
    task.updated_at.isoformat()
  )


def iter_csv_rows(tasks: Iterable[Any], include_header: bool = True) -> Iterator[str]:
  if include_header:
    yield format_csv_line(CSV_HEADER)
  for task in tasks:
    yield format_csv_line(task_to_values(task))
