from rest_framework.permissions import BasePermission, DjangoModelPermissions


def administrador(user):
    return bool(user.is_authenticated and (user.is_superuser or user.groups.filter(name='Administrador').exists()))


def operador(user):
    return bool(user.is_authenticated and (administrador(user) or user.groups.filter(name='Supervisor').exists()))


class PermisosModelo(DjangoModelPermissions):
    perms_map = {**DjangoModelPermissions.perms_map, 'GET': ['%(app_label)s.view_%(model_name)s'],
                 'HEAD': ['%(app_label)s.view_%(model_name)s']}


class SoloAdministrador(BasePermission):
    def has_permission(self, request, view):
        return administrador(request.user)


class TransaccionPropia(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user.is_authenticated and request.user.is_active and
                    (operador(request.user) or request.user.groups.filter(name='Administrativo').exists()))

    def has_object_permission(self, request, view, obj):
        return operador(request.user) or obj.usuario_id == request.user.pk
