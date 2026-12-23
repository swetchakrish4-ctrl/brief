"""Rule-based vague language detection.

This is the deterministic half of the hybrid vague-language detector. AI
contextual analysis covers phrases that are not in this list.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.schemas.analysis import VaguePhrase


@dataclass(frozen=True)
class VagueRule:
    key: str
    pattern: str
    category: str
    explanation: str
    needs_clarification: str
    suggested_question: str
    related_requirement: str


VAGUE_RULES: tuple[VagueRule, ...] = (
    VagueRule(
        key="modern",
        pattern=r"\bmodern\b",
        category="design",
        explanation="'Modern' is subjective and does not define a visual style.",
        needs_clarification="The visual style, layout, typography and colour direction the client expects.",
        suggested_question="Could you share two or three websites whose design you like, so I can match the style you mean by 'modern'?",
        related_requirement="Visual design expectations",
    ),
    VagueRule(
        key="attractive",
        pattern=r"\battractive\b",
        category="design",
        explanation="'Attractive' is a subjective opinion, not a measurable design requirement.",
        needs_clarification="What the client finds attractive: colours, layout, imagery and reference examples.",
        suggested_question="What qualities should make the design attractive to your customers, and do you have reference designs you like?",
        related_requirement="Visual design expectations",
    ),
    VagueRule(
        key="clean",
        pattern=r"\bclean\b",
        category="design",
        explanation="'Clean' is subjective and can mean minimal, uncluttered or simply well organised.",
        needs_clarification="The level of simplicity, spacing and visual detail the client expects.",
        suggested_question="Could you describe what a 'clean' design looks like to you, or share an example website you consider clean?",
        related_requirement="Visual design expectations",
    ),
    VagueRule(
        key="simple",
        pattern=r"\bsimple\b",
        category="scope",
        explanation="'Simple' does not define which features are included or excluded.",
        needs_clarification="Which features and pages are in scope, and what can be left out.",
        suggested_question="Which specific pages and features should be included, and what would make the project feel 'simple' to you?",
        related_requirement="Project scope",
    ),
    VagueRule(
        key="user-friendly",
        pattern=r"\buser[- ]friendly\b",
        category="usability",
        explanation="'User-friendly' is not measurable without defined user tasks.",
        needs_clarification="The key user tasks, target users and usability standard expected.",
        suggested_question="Which tasks should users be able to complete easily, and on which devices?",
        related_requirement="Usability expectations",
    ),
    VagueRule(
        key="fast",
        pattern=r"\bfast\b",
        category="performance",
        explanation="'Fast' is an undefined performance requirement with no measurable target.",
        needs_clarification="The expected page load time, device and network conditions for performance.",
        suggested_question="What page load time or performance target do you expect, and on which devices and connections?",
        related_requirement="Performance expectations",
    ),
    VagueRule(
        key="asap",
        pattern=r"\b(?:asap|a\.s\.a\.p\.?|as soon as possible)\b",
        category="timeline",
        explanation="'ASAP' expresses urgency but does not define a deadline.",
        needs_clarification="The exact launch or delivery date and any fixed milestones.",
        suggested_question="You mentioned ASAP — what is the exact launch date or deadline for the project?",
        related_requirement="Project timeline",
    ),
    VagueRule(
        key="professional",
        pattern=r"\bprofessional\b",
        category="design",
        explanation="'Professional' is subjective and does not define a quality or design standard.",
        needs_clarification="The visual and quality standard the client expects, with examples if possible.",
        suggested_question="What does a 'professional' look mean to you, and could you share examples of websites you consider professional?",
        related_requirement="Quality and design expectations",
    ),
    VagueRule(
        key="advanced",
        pattern=r"\badvanced\b",
        category="scope",
        explanation="'Advanced' does not specify which features or level of functionality is required.",
        needs_clarification="The specific features, roles or capabilities that make the solution 'advanced'.",
        suggested_question="Which specific features would make the solution 'advanced' enough for your needs?",
        related_requirement="Feature scope",
    ),
    VagueRule(
        key="affordable",
        pattern=r"\baffordable\b",
        category="budget",
        explanation="'Affordable' is subjective and does not define a budget range.",
        needs_clarification="The client's budget range or cost expectation.",
        suggested_question="What budget range do you have in mind for this project?",
        related_requirement="Budget",
    ),
    VagueRule(
        key="fully-functional",
        pattern=r"\bfully[- ]functional\b",
        category="scope",
        explanation="'Fully functional' does not define which functions must work or how complete they must be.",
        needs_clarification="The exact features that must be complete and how completeness will be checked.",
        suggested_question="Which features must be fully working at launch, and how will we confirm they are complete?",
        related_requirement="Feature scope",
    ),
    VagueRule(
        key="secure",
        pattern=r"\bsecure\b",
        category="security",
        explanation="'Secure' is not a defined security requirement.",
        needs_clarification="The security standards, data sensitivity and compliance requirements.",
        suggested_question="Which security standards or compliance requirements should the project meet, and what sensitive data will it handle?",
        related_requirement="Security requirements",
    ),
    VagueRule(
        key="scalable",
        pattern=r"\bscalable\b",
        category="technical",
        explanation="'Scalable' does not define expected traffic, growth or load targets.",
        needs_clarification="The expected number of users, products or traffic and the growth the system must support.",
        suggested_question="How many users or visitors do you expect in the first year, and what growth should the solution support?",
        related_requirement="Technical requirements",
    ),
    VagueRule(
        key="high-quality",
        pattern=r"\bhigh[- ]quality\b",
        category="quality",
        explanation="'High quality' is subjective and does not define acceptance criteria.",
        needs_clarification="The quality standards and acceptance criteria that define a good result.",
        suggested_question="What standards or examples would you use to judge whether the final result is 'high quality'?",
        related_requirement="Quality expectations",
    ),
    VagueRule(
        key="similar-to-popular-websites",
        pattern=r"\bsimilar to (?:some |a few |several |any )?(?:popular|well-known|big|famous|top|leading)(?: [a-z0-9'-]+){0,3} (?:websites?|sites?|apps?|platforms?|stores?)\b",
        category="design",
        explanation="Referring to 'popular websites' does not define which site or which specific features to copy.",
        needs_clarification="The exact reference websites and the elements the client wants to take from each.",
        suggested_question="Could you name two or three specific websites you like and tell me which parts of each you want to use?",
        related_requirement="Visual design expectations",
    ),
    VagueRule(
        key="premium-brand",
        pattern=r"\b(?:look|feel|appear)(?:s|ing)? like (?:something )?(?:a )?premium brand(?: would launch)?\b|\bpremium brand (?:would launch|look|feel|style|design)\b",
        category="design",
        explanation="Looking like a 'premium brand' is a subjective expectation with no defined visual direction.",
        needs_clarification="The specific brands, visual style, colours and quality signals the client wants to see.",
        suggested_question="Which brands or websites represent the 'premium' look you want, and what qualities should the design communicate?",
        related_requirement="Visual design expectations",
    ),
)

_COMPILED_RULES: tuple[tuple[VagueRule, re.Pattern[str]], ...] = tuple(
    (rule, re.compile(rule.pattern, re.IGNORECASE)) for rule in VAGUE_RULES
)


def detect_vague_phrases(source_text: str) -> list[VaguePhrase]:
    """Detect known vague phrases and return findings sorted by text position."""
    matches: list[tuple[int, VaguePhrase]] = []
    for rule, pattern in _COMPILED_RULES:
        match = pattern.search(source_text or "")
        if not match:
            continue
        phrase = match.group(0).strip()
        if not phrase:
            continue
        matches.append(
            (
                match.start(),
                VaguePhrase(
                    phrase=phrase,
                    explanation=rule.explanation,
                    needs_clarification=rule.needs_clarification,
                    suggested_question=rule.suggested_question,
                    related_requirement=rule.related_requirement,
                    source="rule_based",
                ),
            )
        )
    matches.sort(key=lambda item: item[0])
    result: list[VaguePhrase] = []
    for index, (_, finding) in enumerate(matches, start=1):
        result.append(finding.model_copy(update={"id": f"V{index:03d}"}))
    return result


def vague_categories_for_text(source_text: str) -> set[str]:
    """Return categories of rule-based vague phrases found in the text."""
    categories: set[str] = set()
    text = source_text or ""
    for rule, pattern in _COMPILED_RULES:
        if pattern.search(text):
            categories.add(rule.category)
    return categories


def rule_keys_for_text(source_text: str) -> set[str]:
    text = source_text or ""
    return {rule.key for rule, pattern in _COMPILED_RULES if pattern.search(text)}
