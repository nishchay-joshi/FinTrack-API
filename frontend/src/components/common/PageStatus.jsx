import SlowServerNotice from "./SlowServerNotice";

// What a page shows until its data has loaded.
function PageStatus({ error, onRetry }) {
    if (error) {
        return (
            <div className="page-status" role="alert">
                <p>{error}</p>
                <button
                    type="button"
                    className="retry-button"
                    onClick={onRetry}
                >
                    Try again
                </button>
            </div>
        );
    }

    return (
        <div className="page-status">
            <p>Loading...</p>
            <SlowServerNotice />
        </div>
    );
}

export default PageStatus;
