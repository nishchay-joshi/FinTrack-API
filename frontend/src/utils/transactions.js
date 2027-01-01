// "+" for money entering the wallet, "-" for money leaving it.
export function getAmountSign(transaction) {
    const isIncoming =
        transaction.transaction_type === "income" ||
        transaction.transfer_direction === "in";

    return isIncoming ? "+" : "-";
}
