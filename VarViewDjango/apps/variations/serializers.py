from rest_framework import serializers
from .models import CeleryTaskRecord


class GeneFeaturesSerializer(serializers.Serializer):
    type = serializers.ChoiceField(choices=['bed', 'gff', 'fasta', 'accession'])
    genomic = serializers.CharField(required=False, allow_blank=True)
    cDNA = serializers.CharField(required=False, allow_blank=True)
    accession = serializers.CharField(required=False, allow_blank=True)
    protein = serializers.CharField(required=False, allow_blank=True)
    geneFeatureBed = serializers.CharField(required=False, allow_blank=True)
    geneFeatureGFF = serializers.CharField(required=False, allow_blank=True)
    numericalVariationFeatureBasic = serializers.CharField(required=False, allow_blank=True)
    textVariationFeatureBasic = serializers.CharField(required=False, allow_blank=True)
    numericalVariationFeature = serializers.JSONField(required=False, default=list)
    textVariationFeature = serializers.JSONField(required=False, default=list)


class VariationFeatureSerializer(serializers.Serializer):
    key = serializers.IntegerField()
    label = serializers.CharField(max_length=100)
    content = serializers.CharField()


class VariationSubmissionSerializer(serializers.Serializer):
    gene_features = GeneFeaturesSerializer()
    variation_features = VariationFeatureSerializer(many=True)
    domain_features = serializers.CharField(required=False, allow_blank=True)


class TaskResponseSerializer(serializers.Serializer):
    task_id = serializers.CharField()
    status = serializers.CharField()
    message = serializers.CharField()


class TaskStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = CeleryTaskRecord
        fields = [
            'task_id',
            'status',
            'task_output',
            'error_message',
            'created_at',
            'started_at',
            'completed_at',
            'destroy_at'
        ]