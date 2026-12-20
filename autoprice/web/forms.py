from flask_wtf import FlaskForm
from wtforms import FloatField, IntegerField, PasswordField, SelectField, StringField, SubmitField
from wtforms.fields.choices import SelectChoice
from wtforms.validators import DataRequired, InputRequired, Length, NumberRange

from autoprice.domain.catalog import VEHICLES
from autoprice.domain.entities import FUELS, TRANSMISSIONS


class AuthForm(FlaskForm):  # type: ignore[misc]
    username = StringField("Логин", validators=[DataRequired(), Length(max=32)])
    password = PasswordField("Пароль", validators=[DataRequired(), Length(max=128)])
    submit = SubmitField("Продолжить")


class CarForm(FlaskForm):  # type: ignore[misc]
    vehicle = SelectField("Марка и модель", choices=[SelectChoice(name, name) for name in VEHICLES])
    fuel_type = SelectField("Топливо", choices=[SelectChoice(k, v) for k, v in FUELS.items()])
    transmission = SelectField(
        "Коробка передач", choices=[SelectChoice(k, v) for k, v in TRANSMISSIONS.items()]
    )
    year = IntegerField(
        "Год выпуска", validators=[InputRequired(), NumberRange(min=2000, max=2020)], default=2018
    )
    mileage_km = IntegerField(
        "Пробег, км", validators=[InputRequired(), NumberRange(min=0, max=520000)], default=70000
    )
    engine_size = FloatField(
        "Объём двигателя, л", validators=[InputRequired(), NumberRange(min=0, max=6.6)], default=1.6
    )
    submit = SubmitField("Рассчитать стоимость")


class LogoutForm(FlaskForm):  # type: ignore[misc]
    submit = SubmitField("Выйти")
