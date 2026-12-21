"""列表接口共用的分页、关键词搜索与稳定排序。"""

from rest_framework import filters, generics
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination


def query_value(request, name):
    """避免同名参数重复提交时默默使用最后一个值。"""
    values = request.query_params.getlist(name)
    if len(values) > 1:
        raise ValidationError({name: ["同一参数只能提交一次。"]})
    return values[0].strip() if values else None


def positive_number(request, name, default):
    value = query_value(request, name)
    if value is None:
        return default
    if not (value.isascii() and value.isdecimal() and len(value) <= 10 and int(value) > 0):
        raise ValidationError({name: ["请输入有效的正整数。"]})
    return int(value)


class ListPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 100

    def get_page_size(self, request):
        size = positive_number(request, self.page_size_query_param, self.page_size)
        if size > self.max_page_size:
            raise ValidationError({"page_size": [f"每页最多 {self.max_page_size} 条。"]})
        return size

    def get_page_number(self, request, paginator):
        page = positive_number(request, self.page_query_param, 1)
        # Django 允许空结果查询第 1 页。空列表的 total_pages 对前端仍为 0。
        if page > paginator.num_pages:
            raise ValidationError({"page": ["页码超出范围。"]})
        return page

    def get_paginated_response(self, data):
        response = super().get_paginated_response(data)
        paginator = self.page.paginator
        response.data.update(
            page=self.page.number,
            page_size=paginator.per_page,
            total_pages=paginator.num_pages if paginator.count else 0,
        )
        return response

    def get_paginated_response_schema(self, schema):
        output = super().get_paginated_response_schema(schema)
        for name in ("page", "page_size", "total_pages"):
            output["properties"][name] = {"type": "integer"}
            output["required"].append(name)
        return output


class KeywordSearch(filters.SearchFilter):
    def get_search_terms(self, request):
        value = query_value(request, self.search_param) or ""
        if len(value) > 100 or "\x00" in value:
            raise ValidationError({"search": ["搜索词应在 100 字以内且不含空字符。"]})
        return super().get_search_terms(request)


class StableOrdering(filters.OrderingFilter):
    """只接受视图显式声明的字段。排序值相同的记录按主键打破平局。"""

    def get_ordering(self, request, queryset, view):
        raw = query_value(request, self.ordering_param)
        fields = list(self.get_default_ordering(view) or ())
        if raw is not None:
            fields = [part.strip() for part in raw.split(",")]
            allowed = set(view.ordering_fields)
            seen = set()
            for term in fields:
                name = term.removeprefix("-")
                if name not in allowed or name in seen:
                    raise ValidationError({"ordering": ["排序字段不支持或重复。"]})
                seen.add(name)

        pk = queryset.model._meta.pk.name
        if not any(term.removeprefix("-") in {pk, "pk"} for term in fields):
            fields.append(pk)
        return fields


class StandardListView(generics.ListAPIView):
    """子类声明允许搜索与排序的字段，分页前先限定可见记录。"""

    pagination_class = ListPagination
    filter_backends = (KeywordSearch, StableOrdering)
    search_fields = ()
    ordering_fields = ()
