import React, { useState, useEffect } from 'react';

export default function Dashboard(props) {
    // useState naming convention violation
    const [count, changeCount] = useState(0);
    
    // Hooks inside condition block
    if (props.isAdmin) {
        useEffect(() => {
            console.log("Admin logged in");
        }, []);
    }

    // Hardcoded client key
    const firebaseApiKey = "AIzaSyD-dummy-key-value-12345";
    
    // useEffect without dependency / cleanup calling state setter
    useEffect(() => {
        // localStorage storing sensitive token
        localStorage.setItem("authToken", "super-secret-user-jwt");
        
        // Direct DOM manipulation
        document.getElementById("status-badge").innerText = "Ready";
    });

    const items = ['Dashboard', 'Profile', 'Settings'];

    return (
        <div {...props}> {/* prop spreading */}
            <h1>Dashboard</h1>
            
            {/* img without alt */}
            <img src="/avatar.png" />
            
            {/* dangerouslySetInnerHTML */}
            <div dangerouslySetInnerHTML={{ __html: props.customHtml }} />
            
            {/* div click handler without keyboard listener */}
            <div onClick={() => alert("Card clicked!")} className="card">
                Click me
            </div>
            
            <ul>
                {/* Array index as key, and missing key prop in some maps */}
                {items.map((item, index) => (
                    <li key={index}>{item}</li>
                ))}
            </ul>
        </div>
    );
}
