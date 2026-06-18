from __future__ import annotations


class CitationBuilder:
    def to_markdown(self, evidence: dict) -> str:
        lines = ["**证据链**："]
        primary = evidence.get("primary_source")
        if primary:
            lines.append(f"- 主来源：[{primary['source_name']} - {primary['title']}]({primary['url']})")
        for source in evidence.get("supporting_sources", []):
            lines.append(f"- 相关来源：[{source['source_name']} - {source['title']}]({source['url']})")
        lines.append("")
        lines.append("**系统判断**：")
        lines.append(f"- 官方来源：{'是' if evidence.get('has_official_source') else '否'}")
        lines.append(f"- 独立来源数：{evidence.get('source_count', 0)}")
        lines.append(f"- 主证据：{'有' if evidence.get('has_primary_evidence') else '无'}")
        return "\n".join(lines)
