public class UserService {
    private String password = "hardcoded-password-value";

    public void exec(String cmd) throws Exception {
        Runtime.getRuntime().exec(cmd);
    }
}
