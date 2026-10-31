from rest_framework import serializers


class LoteParosSerializador(serializers.Serializer):
    paros = serializers.ListField(child=serializers.DictField())
