using UnityEngine;

public class ModeSwitch : MonoBehaviour
{
    [Tooltip("Assign your Meta Passthrough GameObject here")]
    public GameObject passthroughObject;

    public void SetAR()
    {
        if (passthroughObject != null) passthroughObject.SetActive(true);
    }

    public void SetVR()
    {
        if (passthroughObject != null) passthroughObject.SetActive(false);
    }
}
