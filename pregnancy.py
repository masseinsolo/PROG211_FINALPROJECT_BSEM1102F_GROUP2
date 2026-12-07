from datetime import date, timedelta


class Pregnancy:
    """One pregnancy: due date, gestation, trimester and a simple risk check."""

    GESTATION_DAYS = 280
    TRIMESTER_LIMITS = (13, 28)

    def __init__(self, patient_id, lmp_date, gravida=1, pregnancy_id=None):
        self.pregnancy_id = pregnancy_id
        self.patient_id = patient_id
        self.lmp_date = lmp_date
        self.gravida = gravida

    @property
    def lmp_date(self):
        return self.__lmp_date

    @lmp_date.setter
    def lmp_date(self, value):
        if value > date.today():
            raise ValueError("The last menstrual period cannot be in the future.")
        if (date.today() - value).days > 320:
            raise ValueError("That date is more than 320 days ago. Please check it.")
        self.__lmp_date = value

    @property
    def gravida(self):
        return self.__gravida

    @gravida.setter
    def gravida(self, value):
        if value < 1:
            raise ValueError("Gravida (number of pregnancies) must be at least 1.")
        self.__gravida = value

    @staticmethod
    def calculate_edd(lmp_date):
        return lmp_date + timedelta(days=Pregnancy.GESTATION_DAYS)

    @staticmethod
    def vital_sign_alerts(systolic=None, diastolic=None, haemoglobin=None):
        alerts = []
        if (systolic or 0) >= 140 or (diastolic or 0) >= 90:
            alerts.append("High blood pressure (possible pre-eclampsia)")
        if haemoglobin is not None and haemoglobin < 7:
            alerts.append("Severe anaemia")
        return alerts

    def expected_delivery_date(self):
        return Pregnancy.calculate_edd(self.lmp_date)

    def gestation_weeks(self, on=None):
        on = on or date.today()
        return (on - self.lmp_date).days // 7

    def trimester(self):
        weeks = self.gestation_weeks()
        first, second = Pregnancy.TRIMESTER_LIMITS
        if weeks < first:
            return "1st"
        return "2nd" if weeks < second else "3rd"

    def days_to_due(self):
        return (self.expected_delivery_date() - date.today()).days

    def assess_risk(self, age):
        reasons = []
        if age < 18:
            reasons.append("Age under 18")
        elif age >= 35:
            reasons.append("Age 35 or over")
        if self.gravida >= 5:
            reasons.append("5 or more pregnancies")
        return reasons

    def get_summary(self):
        return f"{self.gestation_weeks()} weeks ({self.trimester()} trimester)"
