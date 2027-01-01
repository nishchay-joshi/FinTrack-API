import { useState } from "react";
import api from "../../services/api";
import { useSubmit } from "../../hooks/useSubmit";
import "../../styles/modal.css";

function WalletModal({
    onClose,
    onSuccess,
    wallet = null,
}) {
    const [name, setName] = useState(wallet?.name ?? "");
    const [description, setDescription] = useState(wallet?.description ?? "");
    const { saving, error, submit } = useSubmit();

    function handleSubmit(event) {
        event.preventDefault();

        const payload = { name, description };

        submit(async () => {
            if (wallet) {
                await api.patch(`/api/wallet/${wallet.id}`, payload);
            } else {
                await api.post("/api/wallet/", payload);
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
                    {wallet ? "Edit Wallet" : "Create Wallet"}
                </h2>
                <form onSubmit={handleSubmit}>
                    <div className="form-group">
                        <label>
                            Wallet Name
                        </label>
                        <input
                            type="text"
                            value={name}
                            onChange={(event) => setName(event.target.value)}
                            placeholder="e.g. HDFC Savings"
                            maxLength={50}
                            required
                        />
                    </div>
                    <div className="form-group">
                        <label>
                            Description
                        </label>
                        <input
                            type="text"
                            value={description}
                            onChange={(event) => setDescription(event.target.value)}
                            placeholder="Optional"
                            maxLength={100}
                        />
                    </div>
                    {error && <p className="form-error" role="alert">{error}</p>}
                    <div className="modal-actions">
                        <button
                            type="button"
                            className="secondary-btn"
                            onClick={onClose}
                            disabled={saving}
                        >
                            Cancel
                        </button>
                        <button
                            type="submit"
                            className="primary-btn"
                            disabled={saving}
                        >
                            {saving
                                ? "Saving..."
                                : wallet
                                    ? "Save Changes"
                                    : "Create Wallet"}
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
}

export default WalletModal;