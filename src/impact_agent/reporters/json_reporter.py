from __future__ import annotations

import json

from impact_agent.models import AnalysisResult, to_jsonable


def render_json(result: AnalysisResult) -> str:
    return json.dumps(to_jsonable(result), ensure_ascii=False, indent=2)
