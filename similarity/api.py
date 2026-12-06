"""REST API: сравнение текстов и поиск по корпусу."""
from __future__ import annotations

from rest_framework import serializers, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from documents.models import Document
from similarity.service import compare_and_save, search_corpus


class CompareRequestSerializer(serializers.Serializer):
    left = serializers.CharField(min_length=30, help_text="Первый текст")
    right = serializers.CharField(min_length=30, help_text="Второй текст")
    left_title = serializers.CharField(required=False, allow_blank=True, default="")
    right_title = serializers.CharField(required=False, allow_blank=True, default="")


class SearchRequestSerializer(serializers.Serializer):
    query = serializers.CharField(min_length=20)
    limit = serializers.IntegerField(required=False, default=10, min_value=1, max_value=50)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def compare_api(request):
    """Сравнить два текста и вернуть метрики, вердикт и число совпавших фрагментов."""
    serializer = CompareRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    payload = serializer.validated_data

    from ml.services import predict_pair

    probability, model = predict_pair(payload["left"], payload["right"])

    comparison = compare_and_save(
        owner=request.user,
        left_text=payload["left"],
        right_text=payload["right"],
        left_title=payload.get("left_title", ""),
        right_title=payload.get("right_title", ""),
        probability=probability,
        model_used=model,
    )

    return Response(
        {
            "id": comparison.pk,
            "verdict": comparison.verdict,
            "verdict_metrics": comparison.verdict_metrics,
            "verdict_model": comparison.verdict_model,
            "verdict_model_label": comparison.verdict_model_label,
            "is_conflict": comparison.verdict_conflict,
            "is_refinement": comparison.verdict_refinement,
            "verdict_source": comparison.verdict_source,
            "verdict_display": comparison.get_verdict_display(),
            "scores": comparison.scores,
            "probability": comparison.probability,
            "model": f"{model.name} v{model.version}" if model else None,
            "fragments": comparison.fragments.count(),
            "duration_ms": comparison.duration_ms,
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def search_api(request):
    """Найти похожие документы в корпусе (BM25)."""
    serializer = SearchRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    payload = serializer.validated_data

    corpus = Document.objects.filter(
        is_corpus=True, status=Document.Status.EXTRACTED
    ).select_related("owner")

    results = search_corpus(
        query=payload["query"], queryset=corpus, limit=payload["limit"]
    )

    return Response(
        {
            "query_length": len(payload["query"]),
            "corpus_size": corpus.count(),
            "results": [
                {
                    "document_id": item["document"].pk,
                    "title": item["document"].title,
                    "bm25": item["score"],
                    "relevance": item["rank"],
                }
                for item in results
            ],
        }
    )
