import re

from django.contrib.postgres.search import TrigramWordSimilarity
from django.db import connection
from django.db.models import Case, IntegerField, Value, When

from inventory.models import normalize


def build_relevance_annotation(norm_q):
    """
    Shared relevance annotation for normalized medicine name search:
      0 = normalized search_name starts with query
      1 = a word in name starts with query (separator-agnostic)
      2 = normalized search_name contains query
      3 = salt / extra field match
    """
    word_prefix_re = r'(^|[\s\-_])' + r'[\s\-_]*'.join(re.escape(ch) for ch in norm_q[:40])
    return Case(
        When(search_name__startswith=norm_q, then=Value(0)),
        When(name__iregex=word_prefix_re, then=Value(1)),
        When(search_name__contains=norm_q, then=Value(2)),
        default=Value(3),
        output_field=IntegerField(),
    )


def search_by_name(qs, q, salt_field='salt_composition', extra_icontains=None, extra_istartswith=None):
    """
    Unified two-phase QuerySet search for MasterMedicine and store Medicine.
    Uses separate index-backed ID subqueries combined via UNION to avoid OR seq scans.
    Returns (queryset, is_fuzzy).
    """
    q = (q or '').strip()
    norm_q = normalize(q)
    if not q or len(norm_q) < 2:
        return qs.none(), False

    subqueries = [qs.filter(search_name__contains=norm_q).values('id')]
    if salt_field:
        subqueries.append(qs.filter(**{f'{salt_field}__icontains': q}).values('id'))
    for field in (extra_icontains or ()):
        subqueries.append(qs.filter(**{f'{field}__icontains': q}).values('id'))
    for field in (extra_istartswith or ()):
        subqueries.append(qs.filter(**{f'{field}__istartswith': q}).values('id'))

    matched_ids = subqueries[0]
    for sq in subqueries[1:]:
        matched_ids = matched_ids.union(sq)

    main_qs = (
        qs.filter(id__in=matched_ids)
        .annotate(relevance=build_relevance_annotation(norm_q))
        .order_by('relevance', 'name', 'id')
    )

    if main_qs.exists():
        return main_qs, False

    if connection.vendor == 'postgresql' and len(norm_q) >= 3 and any(c.isalpha() for c in norm_q):
        fuzzy_qs = (
            qs.filter(search_name__trigram_word_similar=norm_q)
            .annotate(
                sim_score=TrigramWordSimilarity(norm_q, 'search_name'),
                relevance=Value(4, output_field=IntegerField()),
            )
            .order_by('-sim_score', 'name', 'id')
        )
        return fuzzy_qs, True

    return main_qs, False


def search_master_medicines(qs, q, include_manufacturer=False):
    """Convenience wrapper for MasterMedicine search returning (queryset, is_fuzzy)."""
    extra = ['manufacturer_name'] if include_manufacturer else None
    return search_by_name(qs, q, salt_field='salt_composition', extra_icontains=extra)
