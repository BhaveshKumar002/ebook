from django.db.models import Case, When, Value, IntegerField, Q

def get_weighted_search_results(queryset, query, fields_weights):
    """
    Annotates and filters a queryset based on weighted relevance.
    
    Args:
        queryset: The base queryset to search.
        query (str): The search query.
        fields_weights (dict): Mapping of field names to their max weight (int).
                               Example: {'title': 10, 'author': 2}
    
    Returns:
        QuerySet: Filtered and sorted by relevance.
    """
    if not query:
        return queryset

    # Build the Q object for filtering (OR condition across all fields)
    filter_q = Q()
    for field in fields_weights.keys():
        filter_q |= Q(**{f"{field}__icontains": query})
    
    # Apply filter first to narrow down results
    queryset = queryset.filter(filter_q)
    
    # Build Case/When conditions for scoring
    # We sum up scores from all fields (though usually one matches)
    # But django's annotate order_by is simpler if we just take the max score or sum.
    # We'll stick to a simple strategy:
    # 1. Exact Match = Weight
    # 2. Starts With = Weight / 2
    # 3. Contains = 1
    
    cases = []
    
    for field, weight in fields_weights.items():
        # Exact Match
        cases.append(When(**{f"{field}__iexact": query, 'then': Value(weight)}))
        # Starts With
        cases.append(When(**{f"{field}__istartswith": query, 'then': Value(weight // 2)}))
        # Contains (Default for the match)
        cases.append(When(**{f"{field}__icontains": query, 'then': Value(1)}))
        
    # Since a field can match multiple conditions (exact implies starts_with),
    # Case() returns the FIRST match. So order matters: Exact -> Start -> Contains.
    # But we have multiple fields. We want the BEST match across ANY field.
    # So we should calculate a score for EACH field, then sum/max them?
    # Simple approach: Calculate 'relevance' as the MAX score achieved across all fields.
    
    # Actually, simpler: just one big Case statement if we prioritize fields?
    # No, 'title match' > 'author match'.
    # So we need to compute score.
    
    # Correct Approach:
    # annotate(
    #    score = Case(
    #       When(title__iexact=q, then=10),
    #       When(title__istartswith=q, then=5),
    #       ...
    #       When(author__iexact=q, then=2),
    #       ...
    #       default=0
    #    )
    # )
    # But Case stops at first match. So we must order the When clauses by priority (Score Descending).
    
    # 1. Generate all possible (Field, Condition, Score) tuples
    conditions = []
    for field, weight in fields_weights.items():
        conditions.append((field, 'iexact', weight))
        conditions.append((field, 'istartswith', weight // 2))
        conditions.append((field, 'icontains', 1))
        
    # 2. Sort by Score Descending
    conditions.sort(key=lambda x: x[2], reverse=True)
    
    # 3. Build Case
    when_clauses = [
        When(**{f"{field}__{lookup}": query, 'then': Value(score)})
        for field, lookup, score in conditions
    ]
    
    queryset = queryset.annotate(
        relevance=Case(
            *when_clauses,
            default=Value(0),
            output_field=IntegerField()
        )
    ).order_by('-relevance') # We append existing order via secondary sort in view if needed
    
    return queryset
