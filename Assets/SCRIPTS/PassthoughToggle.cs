using UnityEngine;

public class PassthroughToggle : MonoBehaviour
{
    public GameObject passthroughObject;

    public void SetAR()
    {
        if (passthroughObject != null)
            passthroughObject.SetActive(true);
    }

    public void SetVR()
    {
        if (passthroughObject != null)
            passthroughObject.SetActive(false);
    }
}
