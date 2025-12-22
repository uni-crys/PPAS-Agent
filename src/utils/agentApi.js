import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000';

export const chatWithGemini = async (message) => {
    // 從 localStorage 取得登入時存下的使用者名稱
    const currentAccount = localStorage.getItem("user"); 
    
    return axios.post(`${API_BASE_URL}/api/agent/chat`, 
        { user_input: message }, // 對應 ChatRequest model
        { 
            headers: { 
                "x-user-account": currentAccount // 作為 Session ID 實作持久化記憶
            } 
        }
    );
};