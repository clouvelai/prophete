import { useState, useEffect, useCallback, useRef } from 'react';

export const useKalshiWebSocket = (url) => {
    const [status, setStatus] = useState('disconnected');
    const [messages, setMessages] = useState([]);
    const ws = useRef(null);

    const connect = useCallback((target) => {
        if (ws.current) {
            ws.current.close();
        }

        setStatus('connecting');
        ws.current = new WebSocket(url);

        ws.current.onopen = () => {
            setStatus('connected_server');
            ws.current.send(JSON.stringify({ target }));
        };

        ws.current.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                if (data.type === 'status') {
                    setStatus(data.status);
                } else if (data.type === 'data') {
                    setMessages((prev) => [...prev, data.payload]);
                } else if (data.type === 'error') {
                    console.error(data.message);
                    setMessages((prev) => [...prev, { type: 'error', msg: data.message }]);
                }
            } catch (e) {
                console.error("Failed to parse message", e);
            }
        };

        ws.current.onclose = () => {
            setStatus('disconnected');
            ws.current = null;
        };

        ws.current.onerror = (error) => {
            console.error("WebSocket error", error);
            setStatus('error');
        };
    }, [url]);

    const disconnect = useCallback(() => {
        if (ws.current) {
            ws.current.close();
        }
    }, []);

    useEffect(() => {
        return () => {
            if (ws.current) {
                ws.current.close();
            }
        };
    }, []);

    return { status, messages, connect, disconnect };
};
