"""Las reglas de las contraseñas (AUTH_PASSWORD_VALIDATORS en config/settings.py): las de Django, con los textos de
NextPlay. Las de Django hablan de usted («Su contraseña no puede asemejarse tanto a su otra información personal») y
salen en Registro, Cambiar contraseña y Recuperar contraseña: en la ayuda bajo la contraseña, una línea por regla, y en
el aviso cuando no se cumple alguna.
"""

from django.contrib.auth import password_validation


class OwnTexts:
    """Los textos de una regla: su línea de la ayuda (help_text) y su aviso (error_message). Pueden llevar los datos
    de la regla, como %(min_length)d en la de la longitud."""

    help_text = ""
    error_message = ""

    def get_help_text(self):
        """La línea de la regla en la ayuda bajo la contraseña, con sus datos puestos.

        Pantallas: Registro, Cambiar contraseña, Recuperar contraseña.
        """
        return self.help_text % vars(self)

    def get_error_message(self):
        """El aviso si la contraseña no cumple la regla; Django le pone luego los datos (la longitud, el campo al que
        se parece).

        Pantallas: Registro, Cambiar contraseña, Recuperar contraseña.
        """
        return self.error_message


class MinimumLengthValidator(OwnTexts, password_validation.MinimumLengthValidator):
    help_text = "Al menos %(min_length)d caracteres."
    error_message = "La contraseña es demasiado corta: tiene que tener al menos %(min_length)d caracteres."


class NumericPasswordValidator(OwnTexts, password_validation.NumericPasswordValidator):
    help_text = "No puede ser solo números."
    error_message = "La contraseña no puede ser solo números."


class CommonPasswordValidator(OwnTexts, password_validation.CommonPasswordValidator):
    help_text = "No puede ser de las más usadas, como «qwerty123» o «barcelona»."
    error_message = "Esa contraseña es de las más usadas: elige otra."


class UserAttributeSimilarityValidator(OwnTexts, password_validation.UserAttributeSimilarityValidator):
    # Mira el usuario y el correo (OPTIONS en config/settings.py): %(verbose_name)s es «nombre de usuario» o «correo
    # electrónico».
    help_text = "No puede parecerse a tu nombre de usuario ni a tu correo."
    error_message = "La contraseña se parece demasiado a tu %(verbose_name)s."
