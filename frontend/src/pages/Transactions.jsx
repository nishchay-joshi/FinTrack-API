import { useState } from "react";
import api, { getErrorMessage } from "../services/api";
import { useFetch } from "../hooks/useFetch";
import PageStatus from "../components/common/PageStatus";
import TransactionTable from "../components/transactions/TransactionTable";
import TransactionModal from "../components/modals/TransactionModal";
import TransferModal from "../components/modals/TransferModal";
import "../styles/transactions.css";

async function fetchTransactionData() {
    const [transactions, wallets, categories] = await Promise.all([
        api.get("/api/transaction/"),
        api.get("/api/wallet/"),
        api.get("/api/category/"),
    ]);

    return {
        transactions: transactions.data,
        wallets: wallets.data,
        categories: categories.data,
    };
}

function namesById(items) {
    return Object.fromEntries(items.map((item) => [item.id, item.name]));
}

function Transactions() {

    const { data, error, reload } = useFetch(fetchTransactionData);
    const [isTransactionModalOpen, setIsTransactionModalOpen] = useState(false);
    const [isTransferModalOpen, setIsTransferModalOpen] = useState(false);
    const [selectedTransaction, setSelectedTransaction] = useState(null);

    async function handleDelete(transaction) {

        const confirmed = window.confirm(
            transaction.transaction_type === "transfer"
                ? "Delete this transfer? Both sides will be removed and the money returned to the source wallet."
                : "Delete this transaction? Its effect on the wallet balance will be reversed."
        );

        if (!confirmed) return;

        try {
            await api.delete(`/api/transaction/${transaction.id}`);
            reload();
        } catch (error) {
            console.error(error);
            alert(getErrorMessage(error));
        }
    }

    return (
        <div className="transactions-page">
            <div className="transactions-header">
                <div>
                    <h1>Transactions</h1>
                    <p>
                        Manage all your income, expenses and transfers.
                    </p>
                </div>
                <div className="transactions-buttons">
                    <button
                        className="new-transaction-button"
                        disabled={!data}
                        onClick={() => {
                            setSelectedTransaction(null);
                            setIsTransactionModalOpen(true);
                        }}
                    >
                        + New Transaction
                    </button>
                    <button
                        className="transfer-button"
                        disabled={!data}
                        onClick={() => setIsTransferModalOpen(true)}
                    >
                        + Transfer
                    </button>
                </div>
            </div>
            {!data || error ? (
                <PageStatus error={error} onRetry={reload} />
            ) : (
                <TransactionTable
                    transactions={data.transactions}
                    walletLookup={namesById(data.wallets)}
                    categoryLookup={namesById(data.categories)}
                    onEdit={(transaction) => {
                        setSelectedTransaction(transaction);
                        setIsTransactionModalOpen(true);
                    }}
                    onDelete={handleDelete}
                />
            )}
            {isTransactionModalOpen && (
                <TransactionModal
                    transaction={selectedTransaction}
                    wallets={data.wallets}
                    categories={data.categories}
                    onClose={() => setIsTransactionModalOpen(false)}
                    onSuccess={reload}
                />
            )}
            {isTransferModalOpen && (
                <TransferModal
                    wallets={data.wallets}
                    onClose={() => setIsTransferModalOpen(false)}
                    onSuccess={reload}
                />
            )}
        </div>
    );
}

export default Transactions;