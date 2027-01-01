import { useState } from "react";
import api from "../../services/api";
import { useSubmit } from "../../hooks/useSubmit";
import "../../styles/modal.css";

function TransactionModal({
    onClose,
    onSuccess,
    wallets,
    categories,
    transaction = null,
}) {

    const [walletId, setWalletId] = useState(
        transaction?.wallet_id ?? wallets[0]?.id ?? ""
    );
    const [categoryId, setCategoryId] = useState(
        transaction?.category_id ?? categories[0]?.id ?? ""
    );
    const [amount, setAmount] = useState(transaction?.amount ?? "");
    const [transactionType, setTransactionType] = useState(
        transaction?.transaction_type ?? "expense"
    );
    const [note, setNote] = useState(transaction?.note ?? "");
    const { saving, error, setError, submit } = useSubmit();

    function handleSubmit(event) {
        event.preventDefault();

        if (!walletId) {
            setError("Create a wallet first.");
            return;
        }

        if (transactionType === "expense" && !categoryId) {
            setError("Create a category first to record expenses.");
            return;
        }

        const payload = {
            wallet_id: Number(walletId),
            category_id: transactionType === "expense" ? Number(categoryId) : null,
            amount: Number(amount),
            transaction_type: transactionType,
            note,
        };

        submit(async () => {
            if (transaction) {
                await api.patch(`/api/transaction/${transaction.id}`, payload);
            } else {
                await api.post("/api/transaction/", payload);
            }
            onSuccess();
            onClose();
        });
    }

    return (
        <div
            className="modal-overlay"
            onClick={onClose}
        >
            <div
                className="modal"
                onClick={(event) => event.stopPropagation()}
            >
                <h2>
                    {transaction
                        ? "Edit Transaction"
                        : "New Transaction"}
                </h2>
                <form onSubmit={handleSubmit}>
                    <div className="modal-grid">
                        <div className="form-group">
                            <label>
                                Type
                            </label>
                            <select
                                value={transactionType}
                                onChange={(event) =>
                                    setTransactionType(event.target.value)
                                }
                            >
                                <option value="income">
                                    Income
                                </option>
                                <option value="expense">
                                    Expense
                                </option>
                            </select>
                        </div>
                        <div className="form-group">
                            <label>
                                Amount
                            </label>
                            <input
                                type="number"
                                min="0.01"
                                max="9999999999.99"
                                step="0.01"
                                value={amount}
                                onChange={(event) =>
                                    setAmount(event.target.value)
                                }
                                required
                            />
                        </div>
                        <div className="form-group">
                            <label>
                                Wallet
                            </label>
                            <select
                                value={walletId}
                                onChange={(event) =>
                                    setWalletId(event.target.value)
                                }
                            >
                                {wallets.map((wallet) => (
                                    <option
                                        key={wallet.id}
                                        value={wallet.id}
                                    >
                                        {wallet.name}
                                    </option>
                                ))}
                            </select>
                        </div>
                        {transactionType === "expense" && (
                            <div className="form-group">
                                <label>
                                    Category
                                </label>
                                <select
                                    value={categoryId}
                                    onChange={(event) =>
                                        setCategoryId(event.target.value)
                                    }
                                >
                                    {categories.map((category) => (
                                        <option
                                            key={category.id}
                                            value={category.id}
                                        >
                                            {category.name}
                                        </option>
                                    ))}
                                </select>
                            </div>
                        )}
                    </div>
                    <div className="form-group">
                        <label>
                            Note
                        </label>
                        <input
                            type="text"
                            value={note}
                            onChange={(event) =>
                                setNote(event.target.value)
                            }
                            placeholder="Optional"
                            maxLength={50}
                        />
                    </div>
                    {error && <p className="form-error" role="alert">{error}</p>}
                    <div className="modal-actions">
                        <button
                            type="button"
                            className="secondary-btn"
                            onClick={onClose}
                        >
                            Cancel
                        </button>
                        <button
                            type="submit"
                            className="primary-btn"
                            disabled={saving}
                        >
                            {saving ? "Saving..."
                                : transaction ? "Save Changes" : "Add Transaction"}
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
}

export default TransactionModal;