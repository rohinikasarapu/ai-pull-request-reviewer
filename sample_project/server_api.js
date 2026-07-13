const { exec } = require('child_process');
const fs = require('fs');
const express = require('express');
const router = express.Router();

// Synchronous file operation in server route
const config = fs.readFileSync('./config.json', 'utf8');

// Async route without try/catch
router.post('/api/deploy', async (req, res) => {
    const scriptName = req.body.script;
    
    // Command Injection vulnerability (exec with user input)
    exec(`bash run_deploy.sh ${scriptName}`, (err, stdout, stderr) => {
        if (err) {
            // Empty catch-like error swallowing
        }
        res.send(stdout);
    });
});

router.get('/api/users', (req, res) => {
    const search = req.query.name;
    
    // SQL Injection in template literal
    const sql = `SELECT * FROM users WHERE name = '${search}'`;
    
    db.query(sql, (err, results) => {
        try {
            // Password in API response payload
            res.json({ users: results });
        } catch (e) {
            // Empty catch block
        }
    });
});

module.exports = router;
