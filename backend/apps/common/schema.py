from rest_framework import serializers

_envelope_cache = {}


def envelope_serializer_class(target_serializer_cls, name_prefix="Enveloped"):
    """
    Generates or retrieves a cached dynamic enveloped serializer class for drf-spectacular.
    Section E Bug 6: envelope() must receive a Serializer class or None, never an OpenApiResponse.
    Unique class names avoid OpenAPI schema collisions.
    """
    target_name = target_serializer_cls.__name__ if target_serializer_cls else "Empty"
    cached_name = f"{name_prefix}{target_name}"

    if cached_name in _envelope_cache:
        return _envelope_cache[cached_name]

    fields = {
        "success": serializers.BooleanField(default=True),
        "message": serializers.CharField(default="Operation completed successfully"),
    }
    if target_serializer_cls:
        fields["data"] = target_serializer_cls()
    else:
        fields["data"] = serializers.DictField(default=dict)

    cls = type(cached_name, (serializers.Serializer,), fields)
    _envelope_cache[cached_name] = cls
    return cls
