import { useEffect, useState } from "react";

const DELAY_MS = 4000;

// The hosted API sleeps when idle and can take about a minute to wake up.
// Render this while waiting; it stays hidden unless the wait is a long one.
function SlowServerNotice() {
    const [visible, setVisible] = useState(false);

    useEffect(() => {
        const timer = setTimeout(() => setVisible(true), DELAY_MS);
        return () => clearTimeout(timer);
    }, []);

    if (!visible) return null;

    return (
        <p className="slow-server-notice" role="status">
            Waking up the server. This can take up to a minute.
        </p>
    );
}

export default SlowServerNotice;
