package dev.skillkraft.cloud;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import org.json.JSONException;
import org.json.JSONObject;

/** Calls to the practice server. Every answer is {code, message, data}. */
final class Api {
    String server = "http://10.0.2.2:8000";
    String token = "";

    JSONObject call(String method, String path, JSONObject body) throws IOException, JSONException {
        HttpURLConnection link = open(method, path);
        if (body != null) {
            send(link, "application/json", body.toString().getBytes(StandardCharsets.UTF_8));
        }
        return answer(link);
    }

    JSONObject upload(int parent, String name, byte[] content) throws IOException, JSONException {
        String edge = "----skillkraft" + System.nanoTime();
        ByteArrayOutputStream body = new ByteArrayOutputStream();
        write(body, "--" + edge + "\r\nContent-Disposition: form-data; name=\"parent\"\r\n\r\n" + parent + "\r\n");
        write(body, "--" + edge + "\r\nContent-Disposition: form-data; name=\"file\"; filename=\""
                + name.replace("\"", "'") + "\"\r\nContent-Type: application/octet-stream\r\n\r\n");
        body.write(content);
        write(body, "\r\n--" + edge + "--\r\n");
        HttpURLConnection link = open("POST", "/files/upload");
        send(link, "multipart/form-data; boundary=" + edge, body.toByteArray());
        return answer(link);
    }

    byte[] download(int id) throws IOException {
        HttpURLConnection link = open("GET", "/files/" + id + "/download");
        if (link.getResponseCode() != 200) {
            throw new IOException("Download failed");
        }
        try (InputStream in = link.getInputStream()) {
            return in.readAllBytes();
        }
    }

    private HttpURLConnection open(String method, String path) throws IOException {
        HttpURLConnection link = (HttpURLConnection) new URL(server + "/v1/api" + path).openConnection();
        link.setRequestMethod(method);
        link.setConnectTimeout(5000);
        link.setReadTimeout(20000);
        link.setRequestProperty("Authorization", "Bearer " + token);
        return link;
    }

    private static void send(HttpURLConnection link, String type, byte[] body) throws IOException {
        link.setDoOutput(true);
        link.setRequestProperty("Content-Type", type);
        try (OutputStream out = link.getOutputStream()) {
            out.write(body);
        }
    }

    private static JSONObject answer(HttpURLConnection link) throws IOException, JSONException {
        InputStream stream = link.getResponseCode() < 400 ? link.getInputStream() : link.getErrorStream();
        try (InputStream in = stream) {
            return new JSONObject(new String(in.readAllBytes(), StandardCharsets.UTF_8));
        }
    }

    private static void write(ByteArrayOutputStream out, String text) throws IOException {
        out.write(text.getBytes(StandardCharsets.UTF_8));
    }
}
