# Conversation handler states
(
    # Admin: add employee
    ADMIN_ADD_EMP_WAIT_ID,
    ADMIN_ADD_EMP_WAIT_NAME,
    # Admin: create team
    ADMIN_CREATE_TEAM_NAME,
    # Admin: assign employee to team
    ADMIN_ASSIGN_PICK_EMP,
    ADMIN_ASSIGN_PICK_TEAM,
    # Admin: remove employee from team
    ADMIN_REMOVE_PICK_EMP,
    ADMIN_REMOVE_PICK_TEAM,
    # Order creation
    ORDER_PICK_TEAM,
    ORDER_PICK_DIRECTION,
    ORDER_FIAT_CURRENCY,
    ORDER_FIAT_AMOUNT,
    ORDER_CRYPTO_CURRENCY,
    ORDER_CLIENT_INFO,
    ORDER_CONFIRM,
    # Order completion
    COMPLETE_PICK_ORDER,
    COMPLETE_CRYPTO_AMOUNT,
    COMPLETE_PROFIT,
    COMPLETE_NOTES,
    # Report
    REPORT_PICK_TYPE,
    REPORT_PICK_PERIOD,
    REPORT_CUSTOM_FROM,
    REPORT_CUSTOM_TO,
) = range(22)
