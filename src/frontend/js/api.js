    const data = await res.json();
    if (!res.ok) {
        let msg = 'Request failed';
        if (data.detail) {
            msg = Array.isArray(data.detail)
                ? data.detail.map(e => e.msg || e).join('; ')
                : String(data.detail);
        } else if (data.message) {
            msg = data.message;
        }
        throw new Error(msg);
    }
    return data;