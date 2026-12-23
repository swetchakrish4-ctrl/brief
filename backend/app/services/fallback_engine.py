"""Development fallback analysis engine (rule-based, NOT AI).

This engine is used ONLY when no AI provider is configured and the operator
explicitly enables AI_ALLOW_DEV_FALLBACK=true. Every response produced from it
is labelled as a development fallback with is_ai_generated=False.
"""

from __future__ import annotations

import re
from typing import Optional

from app.schemas.analysis import (
    AnalysisData,
    AssumptionItem,
    ConfirmedFinding,
    DependencyItem,
    MissingFinding,
    ResponsibilityItem,
    TimelineItem,
    UnclearFinding,
)
from app.services.rules import extract_explicit_deadline, find_asap_quote, has_asap
from app.services.vague_detector import vague_categories_for_text
from app.utils.text_utils import normalize_whitespace, sentence_around

FALLBACK_NOTICE = (
    "Development fallback used: no AI provider is configured. Results come from a "
    "local rule-based engine, not AI analysis. Configure an AI provider API key for "
    "full AI analysis."
)
FALLBACK_PROVIDER_NAME = "development-fallback"
FALLBACK_MODEL_NAME = "rule-based-v1"

_ECOMMERCE_RE = re.compile(
    r"\b(?:e-?commerce(?:\s+(?:website|site|store|platform))?|online\s+(?:shopping|store)(?:\s+(?:website|site|store))?|"
    r"shopping\s+(?:website|site|app)|product\s+pages?|product\s+catalog(?:ue)?)\b",
    re.IGNORECASE,
)
_PORTFOLIO_RE = re.compile(r"\bportfolio(?:\s+(?:website|site))?\b", re.IGNORECASE)
_APP_RE = re.compile(r"\b(?:mobile\s+app|web\s+app|app|application)\b", re.IGNORECASE)
_PLATFORM_RE = re.compile(r"\b(?:subscription\s+platform|online\s+platform|platform)\b", re.IGNORECASE)
_WEBSITE_RE = re.compile(r"\b(?:website|web\s+site|landing\s+page)\b", re.IGNORECASE)
_BLOG_RE = re.compile(r"\bblog\b", re.IGNORECASE)
_OPTIONAL_RE = re.compile(
    r"\b(?:maybe|possibly|perhaps|if\s+possible|optional(?:ly)?|nice\s+to\s+have|"
    r"would\s+be\s+nice|if\s+we\s+can|might|could\s+be|not\s+sure|if\s+there(?:'s|\s+is)\s+time|"
    r"if\s+time\s+allows)\b",
    re.IGNORECASE,
)
_PAYMENT_RE = re.compile(
    r"\b(?:payment\s+(?:options?|functionality|gateway|integration|processing|system)|"
    r"online\s+payments?|accept\s+payments?|checkout|payments?)\b",
    re.IGNORECASE,
)
_PROVIDERS: tuple[tuple[str, str], ...] = (
    ("razorpay", "Razorpay"),
    ("paypal", "PayPal"),
    ("phonepe", "PhonePe"),
    ("paytm", "Paytm"),
    ("cashfree", "Cashfree"),
    ("stripe", "Stripe"),
    ("braintree", "Braintree"),
    ("authorize.net", "Authorize.Net"),
    ("adyen", "Adyen"),
    ("square", "Square"),
)
_PAGES_RE = re.compile(
    r"\b([A-Z][A-Za-z]+(?:\s*,\s*[A-Z][A-Za-z]+)*(?:\s+and\s+[A-Z][A-Za-z]+)?)\s+pages?\b"
)
_MOBILE_RE = re.compile(
    r"\b(?:works?\s+well\s+on\s+mobile(?:\s+too)?|mobile[-\s]friendly|responsive(?:\s+design)?|"
    r"on\s+mobile(?:\s+devices?)?|mobile\s+(?:devices?|phones?|screens?|version))\b",
    re.IGNORECASE,
)
_TECHNOLOGIES: tuple[tuple[str, str], ...] = (
    (r"\breact\s+native\b", "React Native"),
    (r"\breact(?:\.js|js)?\b", "React"),
    (r"\bnext\.?js\b", "Next.js"),
    (r"\bvue(?:\.js|js)?\b", "Vue"),
    (r"\bangular\b", "Angular"),
    (r"\bnode(?:\.js|js)?\b", "Node.js"),
    (r"\bpython\b", "Python"),
    (r"\bdjango\b", "Django"),
    (r"\bflask\b", "Flask"),
    (r"\bfastapi\b", "FastAPI"),
    (r"\bwordpress\b", "WordPress"),
    (r"\bshopify\b", "Shopify"),
    (r"\blaravel\b", "Laravel"),
    (r"\bphp\b", "PHP"),
    (r"\bflutter\b", "Flutter"),
    (r"\btypescript\b", "TypeScript"),
    (r"\btailwind(?:\s+css)?\b", "Tailwind CSS"),
    (r"\bmongodb\b", "MongoDB"),
    (r"\bpostgres(?:ql)?\b", "PostgreSQL"),
    (r"\bmysql\b", "MySQL"),
    (r"\bfirebase\b", "Firebase"),
    (r"\baws\b", "AWS"),
    (r"\bazure\b", "Azure"),
)
_CLIENT_PROVIDE_RE = re.compile(
    r"\b(?:the\s+)?(?:client|i|we)\s+(?:will|shall|can|is\s+going\s+to|are\s+going\s+to)\s+provide\s+([^.!?\n]+)",
    re.IGNORECASE,
)
_CLIENT_PROVIDES_RE = re.compile(r"\b(?:the\s+)?client\s+provides\s+([^.!?\n]+)", re.IGNORECASE)
_BUDGET_RE = re.compile(
    r"\bbudget\b[^.\n]{0,40}?(?:₹|rs\.?|inr|\$|usd|€|£)\s*\d[\d,]*(?:\.\d+)?|"
    r"(?:₹|rs\.?|inr|\$|usd|€|£)\s*\d[\d,]*(?:\.\d+)?[^.\n]{0,25}\bbudget\b",
    re.IGNORECASE,
)


def _quote(match: re.Match[str]) -> str:
    return match.group(0).strip()


def _find_provider(source: str) -> Optional[tuple[str, str]]:
    for needle, canonical in _PROVIDERS:
        pattern = re.compile(rf"\b{re.escape(needle)}\b", re.IGNORECASE)
        match = pattern.search(source)
        if match:
            return match.group(0).strip(), canonical
    return None


def _find_technologies(source: str) -> list[tuple[str, str, int]]:
    """Return (canonical, quoted_text, start_position) for each requested technology."""
    found: list[tuple[str, str, int]] = []
    taken_spans: list[tuple[int, int]] = []
    for pattern, canonical in _TECHNOLOGIES:
        match = re.search(pattern, source, re.IGNORECASE)
        if not match:
            continue
        start, end = match.span()
        if any(start < t_end and end > t_start for t_start, t_end in taken_spans):
            continue
        taken_spans.append((start, end))
        found.append((canonical, match.group(0).strip(), start))
    found.sort(key=lambda item: item[2])
    return found


def _extract_pages(source: str) -> Optional[tuple[list[str], str]]:
    match = _PAGES_RE.search(source)
    if not match:
        return None
    raw_list = match.group(1)
    pages = [part.strip() for part in re.split(r",\s*|\s+and\s+", raw_list) if part.strip()]
    if len(pages) < 2:
        return None
    return pages, match.group(0).strip()


def _extract_client_provided(source: str) -> Optional[tuple[list[str], str]]:
    match = _CLIENT_PROVIDE_RE.search(source) or _CLIENT_PROVIDES_RE.search(source)
    if not match:
        return None
    obj = match.group(1).strip().rstrip(".,;:")
    obj = re.sub(r"^(?:the|a|an)\s+", "", obj, flags=re.IGNORECASE)
    obj = re.sub(r"\s+for\s+(?:the|this|my)\s+project$", "", obj, flags=re.IGNORECASE)
    items = [
        re.sub(r"^(?:the|a|an)\s+", "", part.strip(), flags=re.IGNORECASE).strip()
        for part in re.split(r",\s*(?:and\s+)?|\s+and\s+|\s*&\s*", obj)
    ]
    items = [item for item in items if item]
    if not items:
        return None
    sentence = sentence_around(source, match.start(), match.end())
    return items, sentence


def _join_list(items: list[str]) -> str:
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return ", ".join(items[:-1]) + " and " + items[-1]


def run_fallback_analysis(source_text: str) -> AnalysisData:
    """Produce a rule-based analysis draft. Post-processing validates evidence."""
    source = source_text.strip()
    confirmed: list[ConfirmedFinding] = []
    unclear: list[UnclearFinding] = []
    missing: list[MissingFinding] = []
    timeline: list[TimelineItem] = []
    responsibilities: list[ResponsibilityItem] = []
    dependencies: list[DependencyItem] = []
    assumptions: list[AssumptionItem] = []

    def add_confirmed(title: str, description: str, quote: str, category: str) -> None:
        confirmed.append(
            ConfirmedFinding(
                title=title,
                description=description,
                source_quote=quote,
                category=category,
            )
        )

    ecommerce_match = _ECOMMERCE_RE.search(source)
    portfolio_match = _PORTFOLIO_RE.search(source)
    app_match = _APP_RE.search(source)
    platform_match = _PLATFORM_RE.search(source)
    website_match = _WEBSITE_RE.search(source)
    blog_match = _BLOG_RE.search(source)
    payment_match = _PAYMENT_RE.search(source)
    mobile_match = _MOBILE_RE.search(source)
    provider = _find_provider(source)
    pages_info = _extract_pages(source)
    client_provided = _extract_client_provided(source)
    explicit_deadline = extract_explicit_deadline(source)
    asap_quote = find_asap_quote(source)
    budget_match = _BUDGET_RE.search(source)

    has_ecommerce = ecommerce_match is not None
    has_portfolio = portfolio_match is not None
    has_app = app_match is not None and website_match is None and not has_ecommerce and not has_portfolio
    has_platform = platform_match is not None and not any(
        (has_ecommerce, has_portfolio, has_app, website_match is not None)
    )
    has_website = website_match is not None or has_ecommerce or has_portfolio
    has_payment = payment_match is not None
    supplied_items = [item.lower() for item in client_provided[0]] if client_provided else []
    logo_supplied = any("logo" in item for item in supplied_items)
    content_supplied = any("content" in item for item in supplied_items)
    product_content_supplied = any(
        keyword in item for item in supplied_items for keyword in ("product", "catalogue", "catalog")
    )
    value_categories = vague_categories_for_text(source)

    project_type_title = ""

    # --- Project type / core request ---------------------------------------
    if has_ecommerce:
        assert ecommerce_match is not None
        quote = _quote(ecommerce_match)
        project_type_title = "E-commerce website"
        add_confirmed(
            project_type_title,
            f"The client requested an e-commerce website (\"{quote}\").",
            quote,
            "project_type",
        )
    elif has_portfolio:
        assert portfolio_match is not None
        quote = _quote(portfolio_match)
        project_type_title = "Portfolio website"
        add_confirmed(
            project_type_title,
            "The client explicitly requested a portfolio website.",
            quote,
            "project_type",
        )
    elif has_app:
        assert app_match is not None
        quote = _quote(app_match)
        project_type_title = "App"
        add_confirmed(
            "App requested",
            "The client explicitly requested an app.",
            quote,
            "project_type",
        )
    elif has_platform:
        assert platform_match is not None
        quote = _quote(platform_match)
        if "subscription" in source.lower():
            project_type_title = "Subscription platform"
            add_confirmed(
                project_type_title,
                "The client requested a subscription-based platform.",
                quote,
                "project_type",
            )
        else:
            project_type_title = "Software platform"
            add_confirmed(
                project_type_title,
                "The client requested a software platform.",
                quote,
                "project_type",
            )
    elif website_match is not None:
        quote = _quote(website_match)
        project_type_title = "Website"
        context = " for the client's business" if re.search(r"\bbusiness\b", source, re.I) else ""
        add_confirmed(
            "Website requested",
            f"The client explicitly requested a website{context}.",
            quote,
            "project_type",
        )
    else:
        project_type_title = "Client project"

    # --- Confirmed features -------------------------------------------------
    if has_ecommerce and re.search(r"\bproduct\s+pages?\b", source, re.I):
        prod_match = re.search(r"\bproduct\s+pages?\b", source, re.I)
        assert prod_match is not None
        add_confirmed(
            "Product pages",
            "The client explicitly requested product pages.",
            _quote(prod_match),
            "feature",
        )
    elif has_ecommerce and re.search(r"\bproduct\s+catalog(?:ue)?\b", source, re.I):
        cat_match = re.search(r"\bproduct\s+catalog(?:ue)?\b", source, re.I)
        assert cat_match is not None
        add_confirmed(
            "Product catalogue",
            "The client explicitly requested a product catalogue.",
            _quote(cat_match),
            "feature",
        )

    if has_payment:
        assert payment_match is not None
        add_confirmed(
            "Payment functionality",
            "The client explicitly requested payment functionality on the website.",
            _quote(payment_match),
            "feature",
        )

    if provider is not None:
        provider_quote, provider_name = provider
        add_confirmed(
            f"Payment provider: {provider_name}",
            f"The client explicitly specified {provider_name} as the payment provider.",
            provider_quote,
            "integration",
        )

    if pages_info is not None:
        pages, pages_quote = pages_info
        add_confirmed(
            f"Pages: {_join_list(pages)}",
            f"The client specified {len(pages)} pages: {_join_list(pages)}.",
            pages_quote,
            "feature",
        )

    for canonical, tech_quote, _ in _find_technologies(source):
        add_confirmed(
            f"Technology: {canonical}",
            f"The client explicitly requested {canonical}.",
            tech_quote,
            "technical",
        )

    if mobile_match is not None:
        mobile_quote = _quote(mobile_match)
        add_confirmed(
            "Mobile-friendly design",
            "The client explicitly asked for the website to work well on mobile devices.",
            mobile_quote,
            "design",
        )

    if blog_match is not None:
        blog_sentence = sentence_around(source, blog_match.start(), blog_match.end())
        optional = bool(_OPTIONAL_RE.search(blog_sentence))
        if optional:
            unclear.append(
                UnclearFinding(
                    title="Blog (optional)",
                    description="The client mentioned a blog as a possible addition, not a confirmed requirement.",
                    reason=(
                        "The client described the blog as optional, so it is not a confirmed "
                        "requirement for the initial scope."
                    ),
                    source_quote=blog_sentence,
                    suggested_question=(
                        "Should the blog be included in the initial release, or can it be left "
                        "for a later phase?"
                    ),
                    category="feature",
                )
            )
        else:
            add_confirmed(
                "Blog",
                "The client explicitly requested a blog.",
                blog_sentence,
                "feature",
            )

    if explicit_deadline is not None:
        sentence, date_text = explicit_deadline
        add_confirmed(
            "Project deadline",
            f"The client stated the project deadline as {date_text}.",
            sentence,
            "timeline",
        )
        timeline.append(
            TimelineItem(
                item="Project deadline",
                date=date_text,
                status="confirmed",
                source_quote=sentence,
            )
        )
    elif asap_quote:
        timeline.append(
            TimelineItem(
                item="Exact project deadline",
                date=None,
                status="to_be_confirmed",
                source_quote=asap_quote,
            )
        )

    if client_provided is not None:
        items, sentence = client_provided
        add_confirmed(
            f"Client-provided: {_join_list(items)}",
            f"The client explicitly stated that they will provide: {_join_list(items)}.",
            sentence,
            "responsibility",
        )
        for item in items:
            responsibilities.append(
                ResponsibilityItem(
                    party="client",
                    responsibility=f"Provide the {item}" if not item.startswith(("the ", "a ", "an ")) else f"Provide {item}",
                    status="confirmed",
                    source_quote=sentence,
                )
            )

    if budget_match is not None:
        budget_quote = sentence_around(source, budget_match.start(), budget_match.end())
        add_confirmed(
            "Budget",
            f"The client stated a budget: {budget_quote}",
            budget_quote,
            "budget",
        )

    # --- Missing information ------------------------------------------------
    if explicit_deadline is None:
        if asap_quote:
            missing.append(
                MissingFinding(
                    title="Exact launch date",
                    reason="The client asked for the project 'ASAP', but did not give an exact deadline.",
                    impact="The delivery timeline, milestones and effort estimate cannot be planned without a confirmed date.",
                    priority="high",
                    suggested_question="You mentioned ASAP — what is the exact launch date or deadline?",
                    category="timeline",
                )
            )
        else:
            missing.append(
                MissingFinding(
                    title="Exact launch date",
                    reason="The client did not state a target launch date or project deadline.",
                    impact="The delivery timeline, milestones and effort estimate cannot be planned without a confirmed date.",
                    priority="high",
                    suggested_question="What is the exact launch date or deadline for the project?",
                    category="timeline",
                )
            )

    if budget_match is None:
        asked_cost = bool(re.search(r"\b(?:cost|price|pricing|quote|how much|charges?)\b", source, re.I))
        missing.append(
            MissingFinding(
                title="Budget range",
                reason=(
                    "The client asked about cost but did not state a budget range."
                    if asked_cost
                    else "The client did not mention a budget or expected cost."
                ),
                impact="Solution options and scope cannot be matched to the client's budget.",
                priority="medium",
                suggested_question="What budget range do you have in mind for the project?",
                category="budget",
            )
        )

    if "design" in value_categories:
        missing.append(
            MissingFinding(
                title="Design direction and references",
                reason=(
                    "The client described the visual style with subjective words and did not "
                    "provide reference websites or brand guidelines."
                ),
                impact="Design work may need rework if the expected visual style is not agreed.",
                priority="medium",
                suggested_question=(
                    "Could you share two or three websites or designs you like, and any brand "
                    "guidelines or logo files?"
                ),
                category="design",
            )
        )

    if has_payment and provider is None:
        missing.append(
            MissingFinding(
                title="Payment provider",
                reason=(
                    "The client requested payment functionality but did not specify a payment "
                    "provider or payment methods."
                ),
                impact=(
                    "The payment integration, checkout flow and fees cannot be planned until "
                    "the provider and payment methods are agreed."
                ),
                priority="high",
                suggested_question="Which payment methods and payment provider would you like to support?",
                category="integrations",
            )
        )

    if has_ecommerce and not product_content_supplied:
        missing.append(
            MissingFinding(
                title="Product catalogue content",
                reason=(
                    "The client did not specify how many products will be listed or who will "
                    "provide product names, descriptions, prices and images."
                ),
                impact="The catalogue cannot be built or populated without product data.",
                priority="high",
                suggested_question=(
                    "How many products will be included at launch, and who will provide product "
                    "names, descriptions, prices and images?"
                ),
                category="content",
            )
        )

    if has_app:
        missing.append(
            MissingFinding(
                title="Target platform",
                reason=(
                    "The client asked for an app but did not specify whether it should run on "
                    "iOS, Android, web or multiple platforms."
                ),
                impact="The technology, design and testing effort depend on the target platforms.",
                priority="high",
                suggested_question="Which platforms should the app support: iOS, Android, web, or more than one?",
                category="platform",
            )
        )
        missing.append(
            MissingFinding(
                title="App purpose and features",
                reason="The client did not describe what the app should do or which features are needed.",
                impact="The scope and effort cannot be estimated without the app's purpose and features.",
                priority="high",
                suggested_question="What should the app do, and which features are needed for the first release?",
                category="feature",
            )
        )

    if has_website and not has_app:
        if not has_ecommerce and not has_portfolio and pages_info is None:
            missing.append(
                MissingFinding(
                    title="Website pages and features",
                    reason="The client did not list the pages or features the website should include.",
                    impact="The scope and effort estimate depend on the pages and features required.",
                    priority="high",
                    suggested_question="Which pages and features should the website include?",
                    category="feature",
                )
            )
        if not re.search(r"\b(?:domain|hosting|host)\b", source, re.I):
            missing.append(
                MissingFinding(
                    title="Domain and hosting",
                    reason="The client did not mention whether a domain name and hosting are already available.",
                    impact="The website cannot go live without a domain and hosting, and this affects setup and cost.",
                    priority="medium",
                    suggested_question=(
                        "Do you already have a domain name and hosting, or should these be "
                        "arranged as part of the project?"
                    ),
                    category="integrations",
                )
            )

    if has_portfolio and not content_supplied:
        missing.append(
            MissingFinding(
                title="Portfolio content",
                reason="The client did not specify who will provide the portfolio text, project examples and images.",
                impact="The portfolio pages cannot be completed without the client's project content.",
                priority="high",
                suggested_question=(
                    "Who will provide the portfolio content and images, and how many projects "
                    "should be shown?"
                ),
                category="content",
            )
        )

    # --- Dependencies -------------------------------------------------------
    def add_dependency(
        name: str,
        why_needed: str,
        related: str,
        owner: str = "Client",
        explicit: bool = False,
        quote: Optional[str] = None,
    ) -> None:
        if any(d.name.casefold() == name.casefold() for d in dependencies):
            return
        dependencies.append(
            DependencyItem(
                name=name,
                why_needed=why_needed,
                related_requirement=related or None,
                suggested_owner=owner,
                status="explicitly_stated" if explicit and quote else "suggested",
                source_quote=quote if explicit else None,
            )
        )

    related_main = project_type_title or "Project"
    related_payment = "Payment functionality" if has_payment else related_main

    if has_ecommerce:
        add_dependency(
            "Product catalogue",
            "Product data (names, descriptions and prices) is needed to build the product pages.",
            related_main,
            explicit=product_content_supplied,
            quote=client_provided[1] if client_provided and product_content_supplied else None,
        )
        add_dependency(
            "Product images",
            "Images are needed for product listings and product detail pages.",
            related_main,
            explicit=bool(client_provided and any("image" in i for i in supplied_items)),
            quote=client_provided[1] if client_provided and any("image" in i for i in supplied_items) else None,
        )
        add_dependency(
            "Product descriptions",
            "Buyers need product descriptions, and someone must supply the wording.",
            related_main,
        )
        add_dependency(
            "Brand logo",
            "The brand logo is needed for the website header, footer and favicon.",
            related_main,
            explicit=logo_supplied,
            quote=client_provided[1] if client_provided and logo_supplied else None,
        )
    if has_ecommerce or has_portfolio or (website_match is not None and not has_app):
        add_dependency(
            "Brand logo",
            "The brand logo is needed for the website header, footer and favicon.",
            related_main,
            explicit=logo_supplied,
            quote=client_provided[1] if client_provided and logo_supplied else None,
        )
        add_dependency(
            "Domain and hosting access",
            "The website must be published on a domain and hosting environment.",
            related_main,
        )
    if has_portfolio:
        add_dependency(
            "Portfolio text and images",
            "Project examples, text and images are needed to fill the portfolio pages.",
            related_main,
            explicit=content_supplied,
            quote=client_provided[1] if client_provided and content_supplied else None,
        )
    if website_match is not None and not has_app and not has_ecommerce and not has_portfolio:
        add_dependency(
            "Website content (text and images)",
            "The website pages need text and images before they can be completed.",
            related_main,
            explicit=content_supplied,
            quote=client_provided[1] if client_provided and content_supplied else None,
        )
        if "design" in value_categories:
            add_dependency(
                "Brand guidelines or design references",
                "Reference designs or brand guidelines are needed to define the visual direction.",
                "Design direction and references",
            )
    if has_payment:
        add_dependency(
            "Payment provider account",
            "A merchant account with the chosen payment provider is needed to accept payments.",
            related_payment,
        )
    if has_app:
        add_dependency(
            "App store developer accounts",
            "Publishing the app requires developer accounts for each target app store.",
            related_main,
        )

    # --- Assumptions (always suggestions) -----------------------------------
    def add_assumption(text: str) -> None:
        if any(a.description.casefold() == text.casefold() for a in assumptions):
            return
        assumptions.append(AssumptionItem(description=text))

    missing_titles_lower = {m.title.lower() for m in missing}
    if "payment provider" in missing_titles_lower:
        add_assumption(
            "The payment provider and payment methods will be confirmed before payment integration starts."
        )
    if "design direction and references" in missing_titles_lower:
        add_assumption("The visual design will follow reference websites approved by the client.")
    if "exact launch date" in missing_titles_lower:
        add_assumption(
            "The delivery timeline will be agreed once the client provides an exact launch date."
        )
    if "budget range" in missing_titles_lower:
        add_assumption(
            "The final scope will be aligned to the client's budget once the budget range is confirmed."
        )
    if "product catalogue content" in missing_titles_lower:
        add_assumption(
            "Product data and images are expected from the client before the catalogue is populated."
        )
    if any(u.title.lower().startswith("blog") for u in unclear):
        add_assumption(
            "The blog is treated as optional and is excluded from the confirmed scope until the client confirms it."
        )
    if "target platform" in missing_titles_lower:
        add_assumption("The app's target platforms will be confirmed before technical planning starts.")

    # --- Title, overview, objective -----------------------------------------
    if has_ecommerce:
        title = "E-commerce Website"
    elif has_portfolio:
        title = "Portfolio Website"
    elif has_app:
        title = "App Project"
    elif has_platform:
        title = "Subscription Platform" if "subscription" in source.lower() else "Software Platform"
    elif website_match is not None:
        title = "Website Project"
    else:
        title = "Client Project"

    confirmed_titles = [
        c.title for c in confirmed if c.category not in {"timeline", "responsibility"}
    ]
    if confirmed_titles:
        overview = "The client requested: " + ", ".join(confirmed_titles) + "."
    else:
        overview = "The client's request does not yet describe the project scope in detail."
    if unclear or missing:
        overview += " Several details still need clarification before development starts."

    if has_ecommerce:
        objective = "Sell products online through a website with product pages"
        objective += " and payment options." if has_payment else "."
        objective += " This objective should be confirmed with the client."
    elif has_portfolio:
        page_text = ""
        if pages_info is not None:
            page_text = f" with {_join_list(pages_info[0])} pages"
        objective = (
            f"Present the client's work through a portfolio website{page_text}. "
            "This objective should be confirmed with the client."
        )
    elif has_app:
        objective = (
            "Build an app as requested by the client. The app's purpose and target "
            "platforms require confirmation."
        )
    elif has_platform:
        if "subscription" in source.lower():
            objective = (
                "Launch a subscription-based platform as described by the client. The pricing "
                "model requires confirmation."
            )
        else:
            objective = (
                "Launch a platform as described by the client. The business model requires confirmation."
            )
    elif website_match is not None:
        if re.search(r"\bbusiness\b", source, re.I):
            objective = "Create a website for the client's business."
        else:
            objective = "Create a website as requested by the client."
        objective += " This objective should be confirmed with the client."
    else:
        objective = "To be confirmed with the client."

    return AnalysisData(
        project_title=title,
        project_overview=overview,
        project_objective=objective,
        confirmed=confirmed,
        unclear=unclear,
        missing=missing,
        vague_phrases=[],
        potential_contradictions=[],
        dependencies=dependencies,
        deliverables=[],
        timeline=timeline,
        responsibilities=responsibilities,
        assumptions=assumptions,
        acceptance_criteria=[],
        checklist=[],
        client_questions=[],
    )
