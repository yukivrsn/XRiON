using UnityEngine;

public enum ControlMode
{
    Controller,
    HandTracking
}

public class ControlModeManager : MonoBehaviour
{
    public static ControlMode CurrentMode = ControlMode.Controller;

    public static void SetMode(ControlMode mode)
    {
        if (CurrentMode == mode)
            return;  // prevent spam

        CurrentMode = mode;
        Debug.Log("CONTROL MODE SWITCHED → " + mode);
    }
}
