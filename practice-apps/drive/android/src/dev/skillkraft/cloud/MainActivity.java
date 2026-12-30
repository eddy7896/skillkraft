package dev.skillkraft.cloud;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ContentValues;
import android.content.Intent;
import android.database.Cursor;
import android.graphics.Bitmap;
import android.net.Uri;
import android.os.Bundle;
import android.os.Environment;
import android.provider.MediaStore;
import android.provider.OpenableColumns;
import android.text.InputType;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.URLEncoder;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** All screens of the app. Every control has a resource id or a visible label for Appium. */
public class MainActivity extends Activity {
    private static final int PICK = 1;
    private static final int PHOTO = 2;
    private static final int VIDEO = 3;

    private final Api api = new Api();
    private final ExecutorService network = Executors.newSingleThreadExecutor();
    private LinearLayout screen;
    private LinearLayout rows;
    private JSONObject user;
    private String view = "files";
    private JSONObject folder;
    private String captchaId = "";
    private Runnable back;

    private interface Request {
        JSONObject run() throws IOException, JSONException;
    }

    private interface Done {
        void with(JSONObject answer) throws JSONException;
    }

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        ScrollView scroll = new ScrollView(this);
        scroll.setFitsSystemWindows(true);
        screen = column();
        screen.setPadding(32, 32, 32, 32);
        scroll.addView(screen);
        setContentView(scroll);
        loginScreen();
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (back != null) {
            back.run();
        } else {
            super.onBackPressed();
        }
    }

    // Network. Shows the server's message as a toast and continues only on success.

    private void request(Request request, Done done) {
        network.execute(() -> {
            try {
                JSONObject answer = request.run();
                runOnUiThread(() -> {
                    String message = answer.optString("message");
                    if (!"Successful".equals(message)) {
                        toast(message);
                    }
                    if (done != null && answer.optInt("code") < 300) {
                        try {
                            done.with(answer);
                        } catch (JSONException error) {
                            toast("Unexpected answer from the server");
                        }
                    }
                });
            } catch (IOException | JSONException error) {
                runOnUiThread(() -> toast("Cannot reach the server"));
            }
        });
    }

    private void change(String method, String path, JSONObject body) {
        request(() -> api.call(method, path, body), answer -> refresh());
    }

    private static JSONObject json(Object... pairs) {
        JSONObject object = new JSONObject();
        try {
            for (int i = 0; i < pairs.length; i += 2) {
                object.put((String) pairs[i], pairs[i + 1]);
            }
        } catch (JSONException error) {
            throw new IllegalStateException(error);
        }
        return object;
    }

    // Signed out.

    private void loginScreen() {
        accountScreen("Sign in", "/auth/login", false);
        button(screen, R.id.show_register, "Register", () -> accountScreen("Register", "/auth/register", true));
        button(screen, R.id.show_reset, "Forgot password",
                () -> accountScreen("Reset password", "/auth/password/reset", true));
    }

    private void accountScreen(String title, String path, boolean withNickname) {
        clear(title);
        back = path.equals("/auth/login") ? null : this::loginScreen;
        EditText server = field(screen, R.id.server, "Server address");
        server.setText(api.server);
        EditText email = field(screen, R.id.email, "Email");
        EditText nickname = withNickname ? field(screen, R.id.nickname, "Nickname") : null;
        EditText password = field(screen, R.id.password, "Password");
        password.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        TextView captcha = label(screen, R.id.captcha, "Tap New code");
        EditText code = field(screen, R.id.code, "Verification code");
        code.setInputType(InputType.TYPE_CLASS_NUMBER);
        Runnable newCode = () -> {
            api.server = server.getText().toString().trim();
            captcha.setText("");
            request(() -> api.call("GET", "/captcha", null), answer -> {
                if (captcha.getParent() == null) {
                    return;  // the screen has changed meanwhile
                }
                captchaId = answer.getJSONObject("data").getString("captcha_id");
                captcha.setText(answer.getJSONObject("data").getString("code"));
                code.setText("");
            });
        };
        button(screen, R.id.new_code, "New code", newCode);
        button(screen, R.id.submit, title, () -> {
            api.server = server.getText().toString().trim();
            JSONObject body = json("email", text(email), "password", text(password), "code", text(code),
                    "captcha_id", captchaId, "nickname", nickname == null ? "" : text(nickname));
            network.execute(() -> {
                try {
                    JSONObject answer = api.call("POST", path, body);
                    runOnUiThread(() -> signedIn(path, answer, newCode));
                } catch (IOException | JSONException error) {
                    runOnUiThread(() -> toast("Cannot reach the server"));
                }
            });
        });
        newCode.run();
    }

    private void signedIn(String path, JSONObject answer, Runnable newCode) {
        toast(answer.optString("message"));
        if (answer.optInt("code") >= 300) {
            newCode.run();
        } else if (path.equals("/auth/login")) {
            user = answer.optJSONObject("data");
            api.token = user.optString("token");
            open("files", null);
        } else {
            loginScreen();
        }
    }

    // Signed in.

    private void open(String next, JSONObject in) {
        view = next;
        folder = in;
        String title = switch (next) {
            case "image" -> "Images";
            case "video" -> "Videos";
            case "document" -> "Documents";
            case "shares" -> "My shares";
            case "recycle" -> "Recycle bin";
            case "admin" -> "Users";
            default -> in == null ? "My Files" : in.optString("name");
        };
        clear(title);
        back = next.equals("files") && in == null ? null : this::up;
        label(screen, R.id.who, user.optString("nickname"));
        label(screen, R.id.who_email, user.optString("email"));
        menu();
        if (next.equals("files")) {
            label(screen, R.id.path, in == null ? "My Files" : in.optString("path"));
            if (in != null) {
                button(screen, R.id.up, "Up", this::up);
            }
            button(screen, R.id.new_folder, "New folder", this::newFolder);
            button(screen, R.id.upload, "Upload", this::chooseUpload);
            EditText search = field(screen, R.id.search, "Search");
            button(screen, R.id.search_go, "Search", () -> search(text(search)));
        }
        rows = column();
        rows.setId(R.id.list);
        screen.addView(rows);
        refresh();
    }

    /** A list in a dialog stays still, so a test can tap an entry reliably. */
    private void menu() {
        List<String> labels = new ArrayList<>();
        List<Runnable> actions = new ArrayList<>();
        String[][] places = {{"files", "My Files"}, {"image", "Images"}, {"video", "Videos"},
            {"document", "Documents"}, {"shares", "My shares"}, {"recycle", "Recycle bin"}};
        for (String[] place : places) {
            add(labels, actions, place[1], () -> open(place[0], null));
        }
        add(labels, actions, "Open a share", this::openShare);
        add(labels, actions, "Change password", this::changePassword);
        if ("admin".equals(user.optString("role"))) {
            add(labels, actions, "Users", () -> open("admin", null));
        }
        add(labels, actions, "Sign out", () -> request(() -> api.call("POST", "/auth/logout", null), answer -> {
            api.token = "";
            loginScreen();
        }));
        button(screen, R.id.menu, "Menu", () -> new AlertDialog.Builder(this).setTitle("Menu")
                .setItems(labels.toArray(new String[0]), (dialog, which) -> actions.get(which).run()).show());
    }

    private void up() {
        int parent = view.equals("files") && folder != null ? folder.optInt("parent") : 0;
        if (parent == 0) {
            open("files", null);
        } else {
            request(() -> api.call("GET", "/files/" + parent, null),
                    answer -> open("files", answer.getJSONObject("data")));
        }
    }

    private int folderId() {
        return folder == null ? 0 : folder.optInt("id");
    }

    private void refresh() {
        String path = switch (view) {
            case "shares" -> "/shares";
            case "recycle" -> "/recycle";
            case "admin" -> "/admin/users";
            case "files" -> "/files?parent=" + folderId();
            default -> "/files?kind=" + view;
        };
        load(path);
    }

    private void search(String words) {
        try {
            load("/files?parent=" + folderId() + "&q=" + URLEncoder.encode(words, "UTF-8"));
        } catch (java.io.UnsupportedEncodingException error) {
            throw new IllegalStateException(error);
        }
    }

    private void load(String path) {
        LinearLayout target = rows;
        request(() -> api.call("GET", path, null), answer -> {
            target.removeAllViews();
            JSONArray items = answer.getJSONArray("data");
            if (items.length() == 0) {
                label(target, View.NO_ID, "Nothing here");
            }
            for (int i = 0; i < items.length(); i++) {
                addRow(target, items.getJSONObject(i));
            }
        });
    }

    private void addRow(LinearLayout target, JSONObject item) {
        String text;
        String name;
        Runnable tap = null;
        List<String> labels = new ArrayList<>();
        List<Runnable> actions = new ArrayList<>();
        int id = item.optInt("id");
        switch (view) {
            case "shares" -> {
                name = item.optString("name");
                text = name + "\nCode " + item.optString("code") + "   Access " + item.optString("access_code")
                        + "\nExpires " + item.optString("expires");
                add(labels, actions, "Change expiry", () -> chooseDays(days ->
                        change("PUT", "/shares/" + id, json("days", days))));
                add(labels, actions, "Cancel share", () -> change("DELETE", "/shares/" + id, null));
            }
            case "recycle" -> {
                name = item.optString("name");
                text = item.optString("path");
                add(labels, actions, "Restore", () -> change("POST", "/recycle/" + id + "/restore", null));
                add(labels, actions, "Delete for ever", () -> confirm(String.format("Delete %s for ever?", name),
                        () -> change("DELETE", "/recycle/" + id, null)));
            }
            case "admin" -> {
                name = item.optString("nickname");
                boolean disabled = item.optBoolean("disabled");
                text = name + "\n" + item.optString("email") + "\n" + item.optLong("used") + " of "
                        + item.optLong("quota") + " B" + (disabled ? ", disabled" : "");
                if (!"admin".equals(item.optString("role"))) {
                    add(labels, actions, disabled ? "Enable" : "Disable",
                            () -> change("PUT", "/admin/users/" + id, json("disabled", !disabled)));
                    add(labels, actions, "Set space", () -> ask("Space in bytes", item.optString("quota"), value -> {
                        if (value.matches("[0-9]{1,12}")) {
                            change("PUT", "/admin/users/" + id, json("quota", Long.parseLong(value)));
                        } else {
                            toast("Enter a number");
                        }
                    }));
                    add(labels, actions, "Delete user", () -> confirm(String.format("Delete %s?", name),
                            () -> change("DELETE", "/admin/users/" + id, null)));
                }
            }
            default -> {
                name = item.optString("name");
                boolean isFolder = "folder".equals(item.optString("type"));
                text = isFolder ? name + "/" : name;
                if (isFolder) {
                    tap = () -> open("files", item);
                    add(labels, actions, "Open", tap);
                } else {
                    add(labels, actions, "Download", () -> download(id, name));
                    add(labels, actions, "Share", () -> share(id));
                }
                add(labels, actions, "Details", () -> details(id));
                add(labels, actions, "Rename", () -> rename(id, name, isFolder));
                add(labels, actions, "Move", () -> move(id));
                add(labels, actions, "Delete", () -> confirm(String.format("Move %s to the recycle bin?", name),
                        () -> change("DELETE", "/files/" + id, null)));
            }
        }
        LinearLayout row = new LinearLayout(this);
        TextView title = new TextView(this);
        title.setId(R.id.row_name);
        title.setText(text);
        title.setTextSize(16);
        title.setPadding(0, 24, 0, 24);
        if (tap != null) {
            Runnable run = tap;
            title.setOnClickListener(clicked -> run.run());
        }
        row.addView(title, new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1));
        if (!labels.isEmpty()) {
            Button more = button(row, R.id.row_more, "More", () -> new AlertDialog.Builder(this).setTitle(name)
                    .setItems(labels.toArray(new String[0]), (dialog, which) -> actions.get(which).run()).show());
            more.setContentDescription("More " + name);
        }
        target.addView(row);
    }

    private static void add(List<String> labels, List<Runnable> actions, String label, Runnable action) {
        labels.add(label);
        actions.add(action);
    }

    // File actions.

    private void newFolder() {
        ask("Folder name", "", name -> change("POST", "/files/folder", json("name", name, "parent", folderId())));
    }

    private void rename(int id, String name, boolean isFolder) {
        int dot = isFolder ? -1 : name.lastIndexOf('.');
        String ending = dot > 0 ? name.substring(dot) : "";
        ask("New name" + (ending.isEmpty() ? "" : " (" + ending + " is kept)"), dot > 0 ? name.substring(0, dot) : name,
                value -> change("PUT", "/files/" + id, json("name", value.isEmpty() ? "" : value + ending)));
    }

    private void details(int id) {
        request(() -> api.call("GET", "/files/" + id, null), answer -> {
            JSONObject d = answer.getJSONObject("data");
            boolean isFolder = "folder".equals(d.getString("type"));
            String text = "File Type: " + (isFolder ? "Folder" : d.getString("category"))
                    + "\nFile Size: " + d.getLong("size") + " B"
                    + (isFolder ? "\nContains: " + d.getInt("folders") + " folders and " + d.getInt("files") + " files"
                            : "")
                    + "\nPath: " + d.getString("path");
            new AlertDialog.Builder(this).setTitle(d.getString("name")).setMessage(text)
                    .setPositiveButton("Close", null).show();
        });
    }

    private void move(int id) {
        request(() -> api.call("GET", "/files?kind=folder", null), answer -> {
            JSONArray folders = answer.getJSONArray("data");
            String[] names = new String[folders.length() + 1];
            names[0] = "My Files";
            for (int i = 0; i < folders.length(); i++) {
                names[i + 1] = folders.getJSONObject(i).getString("path");
            }
            new AlertDialog.Builder(this).setTitle("Move to").setItems(names, (dialog, which) -> {
                int parent = which == 0 ? 0 : folders.optJSONObject(which - 1).optInt("id");
                change("PUT", "/files/" + id + "/move", json("parent", parent));
            }).show();
        });
    }

    private void share(int id) {
        chooseDays(days -> ask("Access code (empty for a random one)", "", code ->
                request(() -> api.call("POST", "/shares", json("file_id", id, "days", days, "access_code", code)),
                        answer -> open("shares", null))));
    }

    private interface Days {
        void chosen(int days);
    }

    private void chooseDays(Days then) {
        int[] days = {1, 7, 30, 0};
        String[] names = {"1 day", "7 days", "30 days", "Never expires"};
        new AlertDialog.Builder(this).setTitle("Valid for")
                .setItems(names, (dialog, which) -> then.chosen(days[which])).show();
    }

    private void openShare() {
        LinearLayout box = column();
        EditText code = field(box, R.id.code, "Share code");
        EditText access = field(box, R.id.access, "Access code");
        TextView found = label(box, R.id.found, "");
        button(box, R.id.check, "Check", () -> request(() -> api.call("POST", "/shares/check",
                json("code", text(code), "access_code", text(access))), answer -> found.setText(
                answer.getJSONObject("data").getString("name") + ", " + answer.getJSONObject("data").getLong("size")
                        + " B")));
        button(box, R.id.save, "Save to My Files", () -> change("POST", "/shares/save",
                json("code", text(code), "access_code", text(access))));
        new AlertDialog.Builder(this).setTitle("Open a share").setView(box).setNegativeButton("Close", null).show();
    }

    private void changePassword() {
        ask("Current password", "", old -> ask("New password", "", fresh -> request(() ->
                api.call("PUT", "/auth/password", json("old_password", old, "new_password", fresh)), null)));
    }

    private void download(int id, String name) {
        network.execute(() -> {
            try {
                byte[] content = api.download(id);
                ContentValues values = new ContentValues();
                values.put(MediaStore.Downloads.DISPLAY_NAME, name);
                values.put(MediaStore.Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS);
                Uri target = getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values);
                try (OutputStream out = getContentResolver().openOutputStream(target)) {
                    out.write(content);
                }
                runOnUiThread(() -> toast("Downloaded " + name));
            } catch (IOException error) {
                runOnUiThread(() -> toast("Download failed"));
            }
        });
    }

    // Uploading from the file picker or the camera app.

    private void chooseUpload() {
        String[] sources = {"Choose a file", "Take a photo", "Record a video"};
        new AlertDialog.Builder(this).setTitle("Upload").setItems(sources, (dialog, which) -> {
            if (which == 0) {
                Intent pick = new Intent(Intent.ACTION_GET_CONTENT).setType("*/*")
                        .addCategory(Intent.CATEGORY_OPENABLE);
                startActivityForResult(pick, PICK);
            } else if (which == 1) {
                startActivityForResult(new Intent(MediaStore.ACTION_IMAGE_CAPTURE), PHOTO);
            } else {
                startActivityForResult(new Intent(MediaStore.ACTION_VIDEO_CAPTURE), VIDEO);
            }
        }).show();
    }

    @Override
    @SuppressWarnings("deprecation")
    protected void onActivityResult(int code, int result, Intent data) {
        super.onActivityResult(code, result, data);
        if (result != RESULT_OK || data == null) {
            return;
        }
        int parent = folderId();
        String stamp = String.valueOf(System.currentTimeMillis());
        try {
            if (code == PHOTO) {
                Bitmap picture = (Bitmap) data.getExtras().get("data");
                ByteArrayOutputStream out = new ByteArrayOutputStream();
                picture.compress(Bitmap.CompressFormat.JPEG, 90, out);
                send(parent, "IMG_" + stamp + ".jpg", out.toByteArray());
            } else {
                Uri source = data.getData();
                String name = code == VIDEO ? "VID_" + stamp + ".mp4" : nameOf(source, "file_" + stamp);
                try (InputStream in = getContentResolver().openInputStream(source)) {
                    // One byte over the server's limit is enough for it to refuse.
                    send(parent, name, in.readNBytes(20_000_001));
                }
            }
        } catch (IOException error) {
            toast("Could not read the file");
        }
    }

    private void send(int parent, String name, byte[] content) {
        request(() -> api.upload(parent, name, content), answer -> refresh());
    }

    private String nameOf(Uri source, String fallback) {
        try (Cursor cursor = getContentResolver().query(source, null, null, null, null)) {
            int column = cursor == null ? -1 : cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME);
            return column >= 0 && cursor.moveToFirst() ? cursor.getString(column) : fallback;
        }
    }

    // Small view helpers.

    private void clear(String title) {
        screen.removeAllViews();
        label(screen, R.id.title, title).setTextSize(24);
    }

    private LinearLayout column() {
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        return box;
    }

    private TextView label(LinearLayout into, int id, String text) {
        TextView view = new TextView(this);
        view.setId(id);
        view.setText(text);
        view.setTextSize(16);
        into.addView(view);
        return view;
    }

    private EditText field(LinearLayout into, int id, String hint) {
        EditText view = new EditText(this);
        view.setId(id);
        view.setHint(hint);
        view.setSingleLine(true);
        into.addView(view);
        return view;
    }

    private Button button(LinearLayout into, int id, String text, Runnable action) {
        Button view = new Button(this);
        view.setId(id);
        view.setText(text);
        view.setAllCaps(false);
        view.setOnClickListener(clicked -> action.run());
        into.addView(view);
        return view;
    }

    private static String text(EditText field) {
        return field.getText().toString().trim();
    }

    private void toast(String message) {
        Toast.makeText(this, message, Toast.LENGTH_SHORT).show();
    }

    private interface Text {
        void entered(String value);
    }

    private void ask(String title, String value, Text then) {
        EditText input = new EditText(this);
        input.setId(R.id.input);
        input.setSingleLine(true);
        input.setText(value);
        new AlertDialog.Builder(this).setTitle(title).setView(input)
                .setPositiveButton("OK", (dialog, which) -> then.entered(text(input)))
                .setNegativeButton("Cancel", null).show();
    }

    private void confirm(String question, Runnable then) {
        new AlertDialog.Builder(this).setMessage(question)
                .setPositiveButton("OK", (dialog, which) -> then.run()).setNegativeButton("Cancel", null).show();
    }
}
