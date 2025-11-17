using System.Collections;
using UnityEngine;
using UnityEngine.Networking;
using UnityEngine.UI;
using TMPro;

public class RoverController : MonoBehaviour
{
    [Header("Raspberry Pi")]
    [Tooltip("Use http://<pi-ip>:5000")]
    public string piIP = "http://192.168.4.1:5000";

    [Header("UI")]
    public TextMeshProUGUI actionText;
    public TextMeshProUGUI distanceText;
    public Slider speedSlider;

    [Header("Polling")]
    public float statusPollInterval = 0.5f;

    private string currentAction = "stop";
    private float currentSpeed = 70f;

    private void Start()
    {
        if (speedSlider != null)
        {
            speedSlider.minValue = 0;
            speedSlider.maxValue = 100;
            speedSlider.value = currentSpeed;
            speedSlider.onValueChanged.AddListener(OnSpeedChanged);
        }

        StartCoroutine(StatusUpdater());
    }

    // Button API
    public void SendCommand(string cmd)
    {
        currentAction = cmd;
        if (actionText != null) actionText.text = cmd.ToUpper();
        StartCoroutine(PostJson("/api/command", "{\"command\":\"" + cmd + "\"}"));
    }

    public void Forward() => SendCommand("forward");
    public void Backward() => SendCommand("backward");
    public void Left() => SendCommand("left");
    public void Right() => SendCommand("right");
    public void Stop() => SendCommand("stop");

    public void ShutdownPi()
    {
        // Immediate stop locally first
        Stop();
        StartCoroutine(PostJson("/api/shutdown", "{}"));
    }

    // Speed
    public void OnSpeedChanged(float value)
    {
        currentSpeed = value;
        StartCoroutine(PostJson("/api/speed", "{\"speed\":" + Mathf.RoundToInt(currentSpeed) + "}"));
    }

    // Periodic status polling
    IEnumerator StatusUpdater()
    {
        while (true)
        {
            string url = piIP.TrimEnd('/') + "/api/status";
            using (UnityWebRequest www = UnityWebRequest.Get(url))
            {
                www.timeout = 2;
                yield return www.SendWebRequest();

#if UNITY_2020_1_OR_NEWER
                if (www.result == UnityWebRequest.Result.ConnectionError || www.result == UnityWebRequest.Result.ProtocolError)
#else
                if (www.isNetworkError || www.isHttpError)
#endif
                {
                    if (distanceText != null) distanceText.text = "--";
                }
                else
                {
                    string json = www.downloadHandler.text;
                    try
                    {
                        RoverStatus stat = JsonUtility.FromJson<RoverStatus>(json);
                        if (actionText != null) actionText.text = stat.action.ToUpper();
                        if (distanceText != null) distanceText.text = stat.distance.ToString();
                    }
                    catch
                    {
                        if (distanceText != null) distanceText.text = "--";
                    }
                }
            }
            yield return new WaitForSeconds(statusPollInterval);
        }
    }

    IEnumerator PostJson(string endpoint, string json)
    {
        string url = piIP.TrimEnd('/') + endpoint;
        using (UnityWebRequest www = new UnityWebRequest(url, "POST"))
        {
            byte[] body = System.Text.Encoding.UTF8.GetBytes(json);
            www.uploadHandler = new UploadHandlerRaw(body);
            www.downloadHandler = new DownloadHandlerBuffer();
            www.SetRequestHeader("Content-Type", "application/json");
            www.timeout = 2;
            yield return www.SendWebRequest();
            // We ignore response - fire&forget pattern
        }
    }
}

[System.Serializable]
public class RoverStatus
{
    public string action;
    public int speed;
    public float distance;
}
