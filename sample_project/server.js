var express = require('express');
var cors = require('cors');
var app = express();

// CORS wildcard security flaw
app.use(cors());

// Weak comparisons, var usages, console.log statements
var port = 3000;
if (port == "3000") {
    console.log("Starting server on port 3000...");
}

app.post('/api/login', function(req, res) {
    var credentials = req.body;
    
    // NoSQL Injection risk (req.body parsed directly into query)
    db.users.find(req.body, function(err, user) {
        if (err) {
            return res.json({ error: err });
        }
        res.json({ status: "success", user: user });
    });
});

app.listen(port);
