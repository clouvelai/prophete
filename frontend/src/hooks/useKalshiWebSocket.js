import { useState, useEffect, useCallback, useRef } from 'react';

export const useKalshiWebSocket = (url) => {
    const [status, setStatus] = useState('disconnected');
    const [messages, setMessages] = useState([]);
    const ws = useRef(null);
    const subscriptionTypeRef = useRef('ticker');

    const connect = useCallback((target, subscriptionType = 'ticker') => {
        // Store subscription type for use in onopen
        subscriptionTypeRef.current = subscriptionType;
        
        // Close any existing connection first
        if (ws.current) {
            try {
                // Only close if not already closed
                if (ws.current.readyState === WebSocket.OPEN || ws.current.readyState === WebSocket.CONNECTING) {
                    ws.current.close(1000, 'Reconnecting'); // Normal closure code
                }
            } catch (e) {
                console.warn("Error closing existing WebSocket:", e);
            }
            ws.current = null;
        }

        // Clear messages when starting a new connection
        setMessages([]);
        setStatus('connecting');
        ws.current = new WebSocket(url);

        ws.current.onopen = () => {
            setStatus('connected_server');
            // Send subscription request with type and optional target
            const subscriptionMsg = subscriptionTypeRef.current === 'trade'
                ? { type: 'trade' }  // No target for all trades
                : { type: 'ticker', target };  // Target required for ticker
            ws.current.send(JSON.stringify(subscriptionMsg));
        };

        ws.current.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                if (data.type === 'status') {
                    setStatus(data.status);
                } else if (data.type === 'data') {
                    // Add timestamp when message is received
                    const messageWithTimestamp = {
                        ...data.payload,
                        _receivedAt: new Date().toISOString(),
                        _id: `${Date.now()}-${Math.random()}`
                    };
                    // Prepend new messages so they appear at the top
                    setMessages((prev) => [messageWithTimestamp, ...prev]);
                } else if (data.type === 'error') {
                    console.error(data.message);
                    const errorMessage = {
                        type: 'error',
                        msg: data.message,
                        _receivedAt: new Date().toISOString(),
                        _id: `${Date.now()}-${Math.random()}`
                    };
                    // Prepend error messages so they appear at the top
                    setMessages((prev) => [errorMessage, ...prev]);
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
        // Clear messages when disconnecting
        setMessages([]);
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
