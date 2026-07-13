package sample_project;

import java.io.InputStream;
import java.io.ObjectInputStream; // unused if deserialization check is local
import java.sql.Connection;
import java.sql.Statement;
import java.sql.ResultSet;
import java.util.ArrayList; // unused import

public class userService { // class name not PascalCase

    private String dbPassword = "root_db_master_password"; // hardcoded secret

    public void FetchUser(String name) { // method name not camelCase
        try {
            Connection conn = null;
            Statement stmt = conn.createStatement();
            
            // SQL injection via string concatenation in Statement
            String query = "SELECT * FROM users WHERE name = '" + name + "'";
            ResultSet rs = stmt.executeQuery(query);
            
            while (rs.next()) {
                // System.out.println instead of logger
                System.out.println("Found user: " + rs.getString("id"));
            }
        } catch (Exception e) { // generic Exception catch
            // Empty catch block
        }
    }

    public void deserializeData(InputStream is) {
        try {
            // Dangerous deserialization
            ObjectInputStream ois = new ObjectInputStream(is);
            Object obj = ois.readObject();
        } catch (Exception e) {
            e.printStackTrace();
        }
    }

    public void runSystemCommand(String script) {
        try {
            // Command injection
            Runtime.getRuntime().exec("sh " + script);
        } catch (Exception e) {
        }
    }

    public String concatenateStrings(ArrayList<String> list) {
        String res = "";
        // String concatenation in loop
        for (String s : list) {
            res += s;
        }
        return res;
    }
}
