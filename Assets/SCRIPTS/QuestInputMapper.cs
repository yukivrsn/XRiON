using UnityEngine;
using UnityEngine.XR;

public class QuestInputMapper : MonoBehaviour
{
    [Header("References")]
    public RoverController rover;              // assign your RoverController
    public PassthroughToggle passthrough;      // assign your passthrough toggle

    [Header("Tuning")]
    public float speedStep = 5f;               // speed step per second
    public float deadZone = 0.2f;              // joystick sensitivity deadzone

    private float speed = 70f;
    private bool roverEnabled = true;

    // B button debounce
    private bool prevBState = false;


    // ADD THE UPDATED SCRIPT ************************************************************

    //void Update()
    //{
    //    HandleLeftController();
    //    HandleRightController();
    //}

    void Update()
    {
        if (ControlModeManager.CurrentMode != ControlMode.Controller)
            return;

        HandleLeftController();
        HandleRightController();
    }


    // ============================================================
    // LEFT CONTROLLER
    // ============================================================
    void HandleLeftController()
    {
        InputDevice left = InputDevices.GetDeviceAtXRNode(XRNode.LeftHand);
        if (!left.isValid) return;

        // LEFT STICK — SPEED CONTROL (X axis)
        if (left.TryGetFeatureValue(CommonUsages.primary2DAxis, out Vector2 axis))
        {
            float ax = axis.x;

            if (Mathf.Abs(ax) > deadZone)
            {
                speed += ax * speedStep * Time.deltaTime * 10f;
                speed = Mathf.Clamp(speed, 0f, 100f);
                rover.OnSpeedChanged(speed);
            }
        }

        // Y button → AR Mode (primaryButton on left)
        if (left.TryGetFeatureValue(CommonUsages.primaryButton, out bool yPressed) && yPressed)
        {
            passthrough?.SetAR();
        }

        // X button → VR Mode (secondaryButton on left)
        if (left.TryGetFeatureValue(CommonUsages.secondaryButton, out bool xPressed) && xPressed)
        {
            passthrough?.SetVR();
        }
    }

    // ============================================================
    // RIGHT CONTROLLER
    // ============================================================
    void HandleRightController()
    {
        InputDevice right = InputDevices.GetDeviceAtXRNode(XRNode.RightHand);
        if (!right.isValid) return;

        // RIGHT STICK — MOVEMENT
        if (right.TryGetFeatureValue(CommonUsages.primary2DAxis, out Vector2 axis))
        {
            // Stick centered → stop
            if (axis.magnitude < deadZone)
            {
                if (roverEnabled) rover.Stop();
            }
            else
            {
                // Forward / backward
                if (axis.y > 0.5f) rover.Forward();
                else if (axis.y < -0.5f) rover.Backward();

                // Left / right
                if (axis.x > 0.5f) rover.Right();
                else if (axis.x < -0.5f) rover.Left();
            }
        }

        // A BUTTON → STOP (primary)
        if (right.TryGetFeatureValue(CommonUsages.primaryButton, out bool aPressed) && aPressed)
        {
            rover.Stop();
        }

        // B BUTTON → ON/OFF toggle (secondary)
        if (right.TryGetFeatureValue(CommonUsages.secondaryButton, out bool bState))
        {
            // detect rising edge
            if (bState && !prevBState)
            {
                roverEnabled = !roverEnabled;
                if (!roverEnabled) rover.Stop();
            }
            prevBState = bState;
        }

        // MENU BUTTON → STOP
        if (right.TryGetFeatureValue(CommonUsages.menuButton, out bool menuPressed) && menuPressed)
        {
            rover.Stop();
        }
    }
}
