from django.contrib import admin
from .models import MpesaTransaction, EscrowLedger, FarmCreditLoan

admin.site.register(MpesaTransaction)
admin.site.register(EscrowLedger)
admin.site.register(FarmCreditLoan)
