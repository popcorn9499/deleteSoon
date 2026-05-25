import java.util.ArrayList;
import java.util.List;

public class UserManager {

    private List<String> users = new ArrayList<>();

    public void addUser(String name) {
        if (name != null && name != "") { // 问题1：字符串比较错误
            users.add(name);
            System.out.println("User added: " + name); // 问题2：业务逻辑直接打印
        }
    }

    public void removeUser(String name) {
        for (int i = 0; i < users.size(); i++) {
            if (users.get(i).equals(name)) {
                users.remove(i);
            }
        }
    }

    public void printUsers() {
        for (String user : users) {
            System.out.println(user.toUpperCase());
        }
    }

    public int getUserCount() {
        int count = 0;
        for (String user : users) {
            count++; // 问题3：没必要手动计数
        }
        return count;
    }

    public static void main(String[] args) {
        UserManager manager = new UserManager();

        manager.addUser("Tom");
        manager.addUser("Jerry");
        manager.addUser("");

        manager.printUsers();

        System.out.println(manager.getUserCount());
    }
}