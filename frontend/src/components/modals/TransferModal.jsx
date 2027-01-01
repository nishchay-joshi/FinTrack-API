import { useState } from "react";
import api from "../../services/api";
import { useSubmit } from "../../hooks/useSubmit";
import "../../styles/modal.css";

function TransferModal({
    wallets,
    onClose,
    onSuccess,
}) {

    const [sourceWalletId, setSourceWalletId] = useState(wallets[0]?.id ?? "");
    const [destinationWalletId, setDestinationWalletId] = useState(
        wallets[1]?.id ?? ""
    );
    const [amount, setAmount] = useState("");
    const [note, setNote] = useState("");
    const { saving, error, setError, submit } = useSubmit();

    function handleSubmit(event) {
        event.preventDefault();

        if (wallets.length < 2) {
            setError("You need at least two wallets to make a transfer.");
            return;
        }

        // Select elements return strings, so compare as numbers.
        if (Number(sourceWalletId) === Number(destinationWalletId)) {
            setError("Source and destination wallets must be different.");
            return;
        }

        const payload = {
            source_wallet_id: Number(sourceWalletId),
            destination_wallet_id: Number(destinationWalletId),
            amount: Number(amount),
            note,
        };

        submit(async () => {
            await api.post("/api/transaction/transfer", payload);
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
                <h2>Transfer Money</h2>
                <form onSubmit={handleSubmit}>
                    <div className="modal-grid">
                        <div className="form-group">
                            <label>
                                From Wallet
                            </label>
                            <select
                                value={sourceWalletId}
                                onChange={(event) =>
                                    setSourceWalletId(event.target.value)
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
                        <div className="form-group">
                            <label>
                                To Wallet
                            </label>
                            <select
                                value={destinationWalletId}
                                onChange={(event) =>
                                    setDestinationWalletId(event.target.value)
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
                            {saving
                                ? "Transferring..."
                                : "Transfer"}
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
}

export default TransferModal;